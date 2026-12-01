"""Shared operator safeguards for repeatable Linux/K3s demonstrations.

No credentials are exported. The advisory lock covers mutations, while browser
port-forwards can remain open independently. Each run keeps a fresh directory.
"""

import fcntl
import signal
import socket
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def acquire_demo_lock():
    stream = Path("/run/lock/timesheet-demo.lock").open("a")
    try:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        stream.close()
        raise RuntimeError("Another demo/reset is active. Wait for it or interrupt it cleanly.") from None
    return stream


def interrupt(signum, frame):
    raise KeyboardInterrupt("Demo interrupted; restoring baseline")


def prepare_run(root: Path, label: str):
    lock = acquire_demo_lock()
    for name in ("SIGTERM", "SIGHUP"):
        signal.signal(getattr(signal, name), interrupt)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    output = root / f"{label}-{stamp}-{uuid4().hex[:8]}"
    output.mkdir(parents=True, exist_ok=False)
    print(f"Evidence directory: {output}", flush=True)
    return lock, output


def start_forward(kube, output):
    # A separate random port avoids the persistent browser's 18080 listener.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    log = (output / "frontend-forward.log").open("w")
    process = subprocess.Popen(
        [*kube, "port-forward", "service/frontend", f"{port}:80", "--address=127.0.0.1"],
        stdout=log, stderr=subprocess.STDOUT,
    )
    return process, log, f"http://127.0.0.1:{port}/api"


def announce(message):
    print(f"[{datetime.now(UTC).strftime('%H:%M:%S')} UTC] {message}", flush=True)


def restore_baseline(command, repository=None):
    """Restore controllers/capacity without purging queues, records or volumes."""
    actions = [
        command("delete", "scaledobject/export-workers", "triggerauthentication/rabbitmq-scaler",
                "--ignore-not-found=true", "--timeout=60s", check=False),
        command("set", "env", "deployment/worker", "WORK_DELAY_SECONDS-", check=False),
        command("scale", "statefulset/rabbitmq", "--replicas=1", check=False),
        command("scale", "deployment/worker", "--replicas=1", check=False),
    ]
    if not all(result.returncode == 0 for result in actions):
        return False
    for resource in ("statefulset/rabbitmq", "deployment/worker"):
        result = command("rollout", "status", resource, "--timeout=180s", check=False)
        if result.returncode:
            return False
    # Garbage collection must finish before the next fixed-allocation run.
    for _ in range(30):
        result = command("get", "hpa/keda-hpa-export-workers", check=False)
        if result.returncode and "NotFound" in result.stderr:
            return True
        time.sleep(1)
    return False
