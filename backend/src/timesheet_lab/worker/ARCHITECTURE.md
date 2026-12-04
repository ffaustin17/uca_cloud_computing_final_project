# Worker architecture

`main.run` owns Pika and its channel on the process main thread, continuously servicing AMQP heartbeats. It submits one delivery to a single processing thread. That thread performs database/CSV work and returns an Outcome; the main thread sends ACK/NACK. No Pika channel operation occurs in the processing thread.

`main.process_task` locks the task briefly to record attempts, copies its immutable snapshot, and computes outside DB locks. It then re-locks the task and rechecks terminal state before inserting the result and marking completion in one transaction. Concurrent duplicates serialize at that final lock; the primary key on result task_id adds database enforcement. Completed tasks bypass regeneration on redelivery.

The optional rows-v1 model waits after rendering, based on this task's actual output row count, capped by validated operator settings. A consolidated task includes all selected rows. No row lock is held during rendering/waiting, and the separate AMQP connection thread continues servicing heartbeats. Completed-result redelivery skips both generation and modeled work. Separate rendering/wait histograms preserve the distinction between actual CSV work and simulated service time.

The operator-only `crash_after_commit` DB flag is cleared in the same result transaction. The process exits with code 86 after commit but before ACK. Replacement processing sees the completed result and ACKs, making the failure one-shot and reproducible.

Malformed messages and unknown/terminal-failed task IDs are rejected to DLQ. Generation failures increment durable attempts, retry with bounded delay, and become failed at MAX_ATTEMPTS. DB unavailability before recording an attempt cannot safely ACK or mark terminal failure; reconnect/requeue continues with delay. A DB outage after an ambiguous commit is resolved by checking the saved terminal state on retry.

SIGTERM stops further consumption and drains. Forced termination can repeat computation but cannot create two authoritative results. Graceful shutdown is not used as the correctness mechanism.

The [recovery guardian](../../../../docs/DEMO_RECOVERY.md) targets one pending task only after validating its request/user scope. It pauses the sole idle consumer before arming, starts that original container, and correlates task-specific commit/crash/redelivery/duplicate ACK events. Cleanup clears only its recorded flag and preserves snapshots/results.
