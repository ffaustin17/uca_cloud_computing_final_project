"""Narrow operator-only DB actions, invoked inside the existing API container.

Input is JSON on stdin. No endpoint or application JWT grants these operations.
Task mutations lock and validate the request/user boundary before changing a flag.
"""

import hashlib
import json
import sys
from uuid import UUID

from sqlalchemy import func, select, text

from timesheet_lab.shared.config import settings
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import ExportRequest, ExportResult, ExportTask, OutboxMessage, now


def execute(body):
    action = body["action"]
    if action == "work_config":
        return {
            key: getattr(settings, key)
            for key in (
                "work_model",
                "work_base_seconds",
                "work_seconds_per_row",
                "work_max_seconds",
                "work_delay_seconds",
                "work_iterations",
                "queue",
            )
        }
    with Session() as session:
        session.execute(text("SET LOCAL statement_timeout = '3s'"))
        session.execute(text("SET LOCAL lock_timeout = '3s'"))
        if action in ("arm", "clear"):
            task_id, request_id, user_id = (
                UUID(body[key]) for key in ("task_id", "request_id", "user_id")
            )
            task = session.scalar(
                select(ExportTask)
                .join(ExportRequest)
                .where(
                    ExportTask.id == task_id,
                    ExportTask.request_id == request_id,
                    ExportRequest.user_id == user_id,
                )
                .with_for_update(of=ExportTask)
            )
            if task is None:
                raise ValueError("Target is outside the recorded request/user scope")
            if action == "arm" and (
                task.status != "pending" or session.get(ExportResult, task_id) is not None
            ):
                raise ValueError("Arm requires a pending task without a committed result")
            task.crash_after_commit = action == "arm"
            session.commit()
            return {
                "task_id": str(task_id),
                "armed": task.crash_after_commit,
                "status": task.status,
            }
        if action != "inspect":
            raise ValueError("Unsupported operator DB action")
        identities = [UUID(value) for value in body.get("request_ids", [])]
        if len(identities) > 500:
            raise ValueError("Too many requests")
        tasks = (
            list(session.scalars(select(ExportTask).where(ExportTask.request_id.in_(identities))))
            if identities
            else []
        )
        task_ids = [task.id for task in tasks]
        unpublished = (
            list(
                session.scalars(
                    select(OutboxMessage).where(
                        OutboxMessage.task_id.in_(task_ids), OutboxMessage.published_at.is_(None)
                    )
                )
            )
            if task_ids
            else []
        )
        results = (
            list(session.scalars(select(ExportResult).where(ExportResult.task_id.in_(task_ids))))
            if task_ids
            else []
        )
        return {
            "observed_at": now().isoformat(),
            "scoped_tasks": len(tasks),
            "scoped_unpublished": len(unpublished),
            "scoped_oldest_outbox_seconds": max(
                ((now() - row.created_at).total_seconds() for row in unpublished), default=0
            ),
            "global_unfinished": session.scalar(
                select(func.count())
                .select_from(ExportTask)
                .where(ExportTask.status.in_(["pending", "processing"]))
            ),
            "global_unpublished": session.scalar(
                select(func.count())
                .select_from(OutboxMessage)
                .where(OutboxMessage.published_at.is_(None))
            ),
            "armed_tasks": [str(task.id) for task in tasks if task.crash_after_commit],
            "tasks": [
                {"id": str(task.id), "status": task.status, "attempts": task.attempts}
                for task in tasks
            ],
            "results": [
                {
                    "task_id": str(row.task_id),
                    "checksum": row.checksum,
                    "row_count": row.row_count,
                    "checksum_valid": hashlib.sha256(row.content).hexdigest() == row.checksum,
                }
                for row in results
            ],
        }


def main():
    try:
        print(json.dumps(execute(json.load(sys.stdin))))
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__}))
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
