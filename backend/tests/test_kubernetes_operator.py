"""Operator authority stays bound to recorded workload identities across pod replacement."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("kubernetes_operator", ROOT / "tools/kubernetes_operator.py")
operator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(operator)


def adapter():
    value = operator.Kubernetes.__new__(operator.Kubernetes)
    value.scope = {"workloads": {"worker": {"uid": "owned", "images": ["pinned"]}}}
    value.event_cache = {}
    return value


def workload(uid="owned", image="pinned"):
    return {"metadata": {"uid": uid}, "spec": {"replicas": 1,
             "template": {"spec": {"containers": [{"image": image}]}}}}


@pytest.mark.parametrize("value", [workload(uid="replacement"), workload(image="changed")])
def test_replacement_or_image_drift_rejected_before_mutation(value):
    instance = adapter()
    instance.json = lambda *args: value
    mutations = []
    instance.run = lambda *args, **kwargs: mutations.append(args)
    with pytest.raises(ValueError):
        instance.start({"worker": {"id": "owned"}}, "worker")
    assert not mutations


def test_label_collision_does_not_admit_unrelated_pods():
    instance = adapter()
    instance.workload = lambda service: workload()
    owned = {"metadata": {"uid": "rs-owned", "ownerReferences": [{"uid": "owned", "kind": "Deployment"}]}}
    other = {"metadata": {"uid": "rs-other", "ownerReferences": [{"uid": "foreign", "kind": "Deployment"}]}}
    pods = [{"metadata": {"name": name, "ownerReferences": [{"uid": uid}]}}
            for name, uid in [("ours", "rs-owned"), ("collision", "rs-other")]]
    instance.json = lambda *args: {"items": [owned, other] if args[1] == "replicasets" else pods}
    assert [pod["metadata"]["name"] for pod in instance.pods("worker")] == ["ours"]


def test_generic_exec_does_not_become_arbitrary_cluster_execution():
    instance = adapter()
    with pytest.raises(ValueError):
        instance.call("exec", "-i", "owned", "sh", "-c", "anything")
    with pytest.raises(ValueError):
        instance.call("exec", "-i", "foreign", "python", "-m", "timesheet_lab.demo.operator_db")


def test_current_and_previous_logs_preserve_crash_redelivery_proof_once():
    instance = adapter()
    instance.workload = lambda service: workload()
    instance.pods = lambda service: [{"metadata": {"uid": "pod-new", "name": "worker-new"}}]
    entries = [("2026-12-06T20:00:01Z", "result_committed"),
               ("2026-12-06T20:00:02Z", "injected_crash_after_commit"),
               ("2026-12-06T20:00:03Z", "task_received"),
               ("2026-12-06T20:00:04Z", "task_ack_sent")]

    def logs(*args, **kwargs):
        selected = entries[:2] if "--previous=true" in args else entries[2:]
        return SimpleNamespace(stdout="\n".join(at + " " + json.dumps({"event": event, "task_id": "target",
                                       "redelivered": True, "duplicate": True}) for at, event in selected))

    instance.run = logs
    first = instance.events({"worker": {"id": "owned"}}, "2026-12-06T20:00:00Z", {"target"})
    repeated = instance.events({"worker": {"id": "owned"}}, "2026-12-06T20:00:00Z", {"target"})
    assert [row["event"] for row in first] == [event for _, event in entries]
    assert repeated == first


@pytest.mark.parametrize("value,memory,expected", [("250m", False, .25), ("1000000n", False, .001),
                                                ("128Mi", True, 134217728)])
def test_resource_quantities_use_kubernetes_units(value, memory, expected):
    assert operator.quantity(value, memory=memory) == expected


def test_unknown_resource_unit_is_not_reported_as_zero():
    with pytest.raises(ValueError):
        operator.quantity("12unknown")


@pytest.mark.parametrize("same_owner", [True, False])
def test_cleanup_retry_is_bounded_and_requires_same_owner(monkeypatch, same_owner):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import cloud_demo

    guardian = cloud_demo.Guardian.__new__(cloud_demo.Guardian)
    guardian.state = {"id": "our-run"}
    guardian.control = SimpleNamespace(get=lambda: {"operation": {"id": "our-run" if same_owner else "other-run"}})
    guardian.update = lambda **fields: guardian.state.update(fields)
    attempts = []

    def cleanup(self):
        attempts.append(1)
        if len(attempts) == 1:
            raise TimeoutError("Fresh observation not available yet")
        return "verified"

    monkeypatch.setattr(cloud_demo.recovery.Guardian, "restore", cleanup)
    if same_owner:
        assert guardian.restore() == "verified"
        assert len(attempts) == 2 and guardian.state["restoration_retries"] == 1
    else:
        with pytest.raises(RuntimeError, match="ownership"):
            guardian.restore()
        assert len(attempts) == 1


def test_cleanup_timeout_records_boundary_without_captured_values(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import cloud_demo

    guardian = cloud_demo.Guardian.__new__(cloud_demo.Guardian)
    recorded = {}
    guardian.update = lambda **fields: recorded.update(fields)

    def timeout(self, check, seconds, *, cancellable=False):
        raise TimeoutError("not ready")

    monkeypatch.setattr(cloud_demo.recovery.Guardian, "wait", timeout)
    private_value = "never-persist-captured-values"
    with pytest.raises(TimeoutError):
        guardian.wait(lambda: private_value == "ready", 65)
    assert recorded["wait_timeout_seconds"] == 65
    assert recorded["wait_timeout_condition"].startswith("test_kubernetes_operator.py:")
    assert private_value not in json.dumps(recorded)


@pytest.mark.parametrize("status", [200, 401, 403])
def test_observer_renews_rejected_token_but_preserves_permission_failures(monkeypatch, tmp_path, status):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import cloud_demo
    import httpx

    token = tmp_path / "grafana-observer.token"
    token.write_text("rejected")
    observer = cloud_demo.Observer.__new__(cloud_demo.Observer)
    observer.config = SimpleNamespace(grafana_token_file=token, grafana_url="http://127.0.0.1:13000")
    headers = {"Authorization": "Bearer rejected"}

    def get(path):
        actual = 200 if headers["Authorization"] == "Bearer renewed" else status
        return httpx.Response(actual, request=httpx.Request("GET", observer.config.grafana_url + path))

    observer.grafana = SimpleNamespace(headers=headers, get=get)
    renewals = []

    def renew(arguments, **kwargs):
        assert "--refresh-invalid" in arguments and kwargs["capture_output"]
        renewals.append(arguments)
        token.write_text("renewed")

    monkeypatch.setattr(cloud_demo.subprocess, "run", renew)
    if status == 403:
        with pytest.raises(httpx.HTTPStatusError):
            observer.ensure_grafana_credential()
    else:
        observer.ensure_grafana_credential()
    assert len(renewals) == (1 if status == 401 else 0)
    assert headers["Authorization"] == ("Bearer renewed" if status == 401 else "Bearer rejected")
