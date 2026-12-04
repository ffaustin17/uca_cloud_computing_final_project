"""Narrow operator-only DB actions, invoked inside the existing API container.

Input is JSON on stdin. No endpoint or application JWT grants these operations.
Task mutations lock and validate the request/user boundary before changing a flag.
"""

import hashlib
import json
import math
import sys
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, text

from timesheet_lab.shared.config import settings
from timesheet_lab.shared.db import Session
from timesheet_lab.shared.models import (
    Base,
    ExportRequest,
    ExportResult,
    ExportTask,
    OutboxMessage,
    now,
)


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
        if action in ("snapshot", "release_snapshot"):
            session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        session.execute(text("SET LOCAL statement_timeout = '3s'"))
        session.execute(text("SET LOCAL lock_timeout = '3s'"))
        if action == "release_snapshot":
            return release_snapshot(session)
        if action == "snapshot":
            return snapshot(session, body)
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


def release_snapshot(session):
    """Hash all application rows in one read-only snapshot without exposing their values.

    An idle install/update uses this fingerprint to prove preservation, including
    credentials, immutable snapshots and stored bytes. No application route exposes it.
    """
    digest, counts = hashlib.sha256(), {}
    for table in sorted(Base.metadata.tables):
        # Identifiers come exclusively from model metadata, never operator input.
        rows = sorted(session.scalars(text(f'SELECT row_to_json(t)::text FROM "{table}" t')))
        counts[table] = len(rows)
        digest.update(json.dumps([table, rows], separators=(",", ":")).encode())
    return {
        "schema_revision": session.scalar(text("SELECT version_num FROM alembic_version")),
        "counts": counts,
        "data_sha256": digest.hexdigest(),
        "unfinished": session.scalar(
            select(func.count())
            .select_from(ExportTask)
            .where(ExportTask.status.in_(["pending", "processing"]))
        ),
        "unpublished": session.scalar(
            select(func.count())
            .select_from(OutboxMessage)
            .where(OutboxMessage.published_at.is_(None))
        ),
    }


def snapshot(session, body):
    """Observe one bounded presentation scope in a read-only MVCC snapshot."""
    observed_at = now().timestamp()
    query = select(ExportRequest)
    if "request_ids" in body:
        ids = [UUID(value) for value in body["request_ids"]]
        if len(ids) > 500:
            raise ValueError("Presentation scope exceeds 500 requests")
        query = query.where(ExportRequest.id.in_(ids))
    else:
        users = [UUID(value) for value in body["user_ids"]]
        if not 1 <= len(users) <= 3:
            raise ValueError("UI scope requires 1..3 prepared users")
        query = query.where(
            ExportRequest.user_id.in_(users),
            ExportRequest.created_at >= datetime.fromisoformat(body["since"]),
            ExportRequest.created_at <= datetime.fromisoformat(body["until"]),
        )
    requests = list(session.scalars(query.limit(501)))
    if len(requests) > 500:
        raise ValueError("Presentation scope exceeds 500 requests")
    tasks = list(
        session.scalars(
            select(ExportTask).where(ExportTask.request_id.in_([row.id for row in requests]))
        )
    )
    pending = list(
        session.scalars(
            select(OutboxMessage).where(
                OutboxMessage.task_id.in_([row.id for row in tasks]),
                OutboxMessage.published_at.is_(None),
            )
        )
    )
    accepted_at = {row.id: row.created_at for row in requests}
    latencies = sorted(
        (row.completed_at - accepted_at[row.request_id]).total_seconds()
        for row in tasks
        if row.status == "completed" and row.completed_at
    )
    return {
        "database_at": observed_at,
        "database": {
            "accepted_requests": len(requests),
            "accepted_tasks": len(tasks),
            "completed_tasks": sum(row.status == "completed" for row in tasks),
            "failed_tasks": sum(row.status == "failed" for row in tasks),
            "processing_tasks": sum(row.status == "processing" for row in tasks),
            "outbox_pending": len(pending),
            "oldest_outbox_seconds": max(
                ((now() - row.created_at).total_seconds() for row in pending), default=0
            ),
            "p95_latency_seconds": latencies[math.ceil(0.95 * len(latencies)) - 1]
            if latencies
            else None,
            "historical_results": session.scalar(select(func.count()).select_from(ExportResult)),
        },
        "request_ids": [str(row.id) for row in requests],
        "task_ids": [str(row.id) for row in tasks],
        "accepted": [{"id": str(row.id), "at": row.created_at.timestamp()} for row in requests],
        "committed": [
            {"id": str(row.id), "at": row.completed_at.timestamp()}
            for row in tasks
            if row.status == "completed" and row.completed_at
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
