# Export worker

Entry point: `timesheet-worker`. One consumer per process, prefetch 1, one processing thread. Multiple pods compete on the same RabbitMQ queue.

- [Architecture/navigation](ARCHITECTURE.md)
- [Message, lifecycle, failure and metrics API](API.md)

Requires migrated PostgreSQL and RabbitMQ. TCP 9002 exposes Prometheus metrics. Work uses the accepted snapshot, not current jobs/entries. Defaults add no synthetic workload. See shared backend README for operator-only WORK_ITERATIONS and WORK_DELAY_SECONDS.

The critical rule is **commit result/completion before ACK**. SIGTERM drains in-flight work; SIGKILL/process loss relies on redelivery. Use sufficient Kubernetes termination grace for the calibrated workload.
