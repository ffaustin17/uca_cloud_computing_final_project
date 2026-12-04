"""Deployment command construction with a fake subprocess transport, no cluster."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def deployment():
    spec = importlib.util.spec_from_file_location(
        "deployment", ROOT / "infra/aws/deploy-application.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_existing_credentials_are_preserved_and_migration_wait_precedes_rollout(monkeypatch):
    module, commands = deployment(), []

    def execute(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(module.subprocess, "run", execute)
    monkeypatch.setattr(sys, "argv", ["deploy-application.py", str(ROOT)])
    module.main()
    assert not any("create" in command for command in commands)
    migration = next(i for i, command in enumerate(commands) if "job/migrate-v1" in command)
    api = next(i for i, command in enumerate(commands) if "deployment/api" in command)
    assert migration < api
    assert all(command[:2] == ["/usr/local/bin/k3s", "kubectl"] for command in commands)


def test_inspection_denial_never_becomes_credential_creation(monkeypatch):
    module, commands = deployment(), []

    def execute(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(
            command, 1 if "secret" in command else 0, "", "Forbidden"
        )

    monkeypatch.setattr(module.subprocess, "run", execute)
    monkeypatch.setattr(sys, "argv", ["deploy-application.py", str(ROOT)])
    with pytest.raises(RuntimeError, match="refusing initialization"):
        module.main()
    assert not any("create" in command for command in commands)
    assert not any("-k" in command for command in commands)


def test_failed_secret_creation_does_not_echo_generated_values(monkeypatch, capsys):
    module, issued = deployment(), []

    def execute(command, **kwargs):
        if "secret" in command:
            return subprocess.CompletedProcess(command, 1, "", "NotFound")
        if "create" in command:
            issued.append(kwargs["input"])
            return subprocess.CompletedProcess(command, 1, "", "create denied")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(module.subprocess, "run", execute)
    monkeypatch.setattr(sys, "argv", ["deploy-application.py", str(ROOT)])
    with pytest.raises(RuntimeError, match="Secret creation failed") as error:
        module.main()
    assert issued
    assert issued[0] not in str(error.value) + capsys.readouterr().out
