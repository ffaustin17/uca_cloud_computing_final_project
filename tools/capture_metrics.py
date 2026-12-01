"""Save raw Prometheus range-query evidence for a fixed observation window.

This does not silently interpret missing samples as zero. Inspect coverage before
integrating CPU cores or ready replicas over time to estimate CPU-/worker-seconds.
"""

import argparse
import json
from pathlib import Path

import httpx

QUERIES = {
    "worker_cpu_cores": 'sum(rate(container_cpu_usage_seconds_total{namespace="timesheet-lab",pod=~"worker-.*",container="worker"}[30s]))',
    "worker_memory_bytes": 'sum(container_memory_working_set_bytes{namespace="timesheet-lab",pod=~"worker-.*",container="worker"})',
    "desired_workers": 'kube_deployment_spec_replicas{namespace="timesheet-lab",deployment="worker"}',
    "ready_workers": 'kube_deployment_status_replicas_available{namespace="timesheet-lab",deployment="worker"}',
    "ready_messages": 'sum(rabbitmq_queue_messages_ready{queue="exports"})',
    "unacknowledged_messages": 'sum(rabbitmq_queue_messages_unacked{queue="exports"})',
    "pending_outbox": 'lab_outbox_pending{app="publisher"}',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:9090")
    parser.add_argument("--start", required=True, help="RFC3339 UTC or Unix timestamp")
    parser.add_argument("--end", required=True)
    parser.add_argument("--step", type=int, default=5)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    folder = Path(args.output)
    folder.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=args.url, timeout=30) as client:
        for name, query in QUERIES.items():
            response = client.get(
                "/api/v1/query_range",
                params={
                    "query": query,
                    "start": args.start,
                    "end": args.end,
                    "step": args.step,
                },
            )
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") != "success":
                raise RuntimeError(f"Query failed: {name}")
            (folder / f"{name}.json").write_text(
                json.dumps(
                    {
                        "query": query,
                        "start": args.start,
                        "end": args.end,
                        "step": args.step,
                        "response": payload,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            print(f"{name}: {len(payload['data']['result'])} series")


if __name__ == "__main__":
    main()
