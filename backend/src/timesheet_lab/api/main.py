"""User API with explicit acceptance and snapshot transaction boundaries."""

from contextlib import asynccontextmanager
from uuid import UUID

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session as DBSession

from timesheet_lab.shared.build_info import build_info
from timesheet_lab.shared.config import settings
from timesheet_lab.shared.db import Session, engine, get_session
from timesheet_lab.shared.exports import snapshot
from timesheet_lab.shared.models import (
    ExportRequest,
    ExportResult,
    ExportTask,
    Job,
    OutboxMessage,
    TimeEntry,
    User,
)
from timesheet_lab.shared.observability import configure_logging, event, operations

from .auth import current_user, issue_token, passwords, verify_password
from .schemas import (
    EntryInput,
    EntryOutput,
    ExportInput,
    ExportOutput,
    JobInput,
    JobOutput,
    Login,
    Signup,
    SignupOutput,
    TokenOutput,
    UserOutput,
)


@asynccontextmanager
async def lifespan(app):
    if len(settings.jwt_secret.encode()) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 bytes")
    configure_logging()
    yield


app = FastAPI(
    title="Timesheet Lab API",
    version="0.1.0",
    lifespan=lifespan,
    description="User-owned jobs, time entries and reliable asynchronous CSV exports.",
)


@app.get("/version", tags=["operations"])
def version() -> dict[str, str]:
    """Report the public release identity baked into this API image."""
    return build_info()


def owned(session, model, resource_id, user_id):
    """Return 404 for missing and foreign-owned resources without leaking existence."""
    value = session.scalar(select(model).where(model.id == resource_id, model.user_id == user_id))
    if value is None:
        raise HTTPException(404, "Resource not found")
    return value


def job_view(job):
    return {
        k: getattr(job, k)
        for k in ("id", "name", "position", "start_date", "description", "archived")
    }


def entry_view(entry):
    return {k: getattr(entry, k) for k in ("id", "job_id", "started_at", "ended_at", "notes")}


def export_view(session, request):
    tasks = list(
        session.scalars(
            select(ExportTask)
            .where(ExportTask.request_id == request.id)
            .order_by(ExportTask.created_at, ExportTask.id)
        )
    )
    completed = sum(t.status == "completed" for t in tasks)
    failed = sum(t.status == "failed" for t in tasks)
    status = (
        "completed"
        if completed == len(tasks)
        else "failed"
        if completed + failed == len(tasks)
        else "processing"
    )
    results = {
        r.task_id: r
        for r in session.scalars(
            select(ExportResult).where(ExportResult.task_id.in_([t.id for t in tasks]))
        )
    }
    return {
        "id": request.id,
        "created_at": request.created_at,
        "output_mode": request.mode,
        "start_date": request.snapshot["start_date"],
        "end_date": request.snapshot["end_date"],
        "jobs": request.snapshot["jobs"],
        "status": status,
        "completed": completed,
        "total": len(tasks),
        "tasks": [
            {
                "id": t.id,
                "job_id": t.job_id,
                "status": t.status,
                "attempts": t.attempts,
                "completed_at": t.completed_at,
                "error": t.last_error,
                "filename": results[t.id].filename if t.id in results else None,
                "row_count": results[t.id].row_count if t.id in results else None,
                "checksum": results[t.id].checksum if t.id in results else None,
            }
            for t in tasks
        ],
    }


@app.get("/health/live", tags=["operations"])
def live():
    return {"status": "alive"}


@app.get("/health/ready", tags=["operations"])
def ready():
    """Broker loss must not block acceptance while the database remains writable."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready"}
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database unavailable") from exc


@app.get("/metrics", tags=["operations"], include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/auth/signup", status_code=201, tags=["authentication"], response_model=SignupOutput)
def signup(body: Signup, session: DBSession = Depends(get_session)):
    user = User(
        username=body.username.lower(),
        email=str(body.email),
        password_hash=passwords.hash(body.password),
        timezone=body.timezone,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(409, "Username already exists") from exc
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "timezone": user.timezone,
    }


@app.post("/auth/login", tags=["authentication"], response_model=TokenOutput)
def login(body: Login, session: DBSession = Depends(get_session)):
    user = session.scalar(select(User).where(User.username == body.username.lower()))
    if user is None or not verify_password(user.password_hash, body.password):
        raise HTTPException(401, "Incorrect username or password")
    return {
        "access_token": issue_token(user),
        "token_type": "bearer",
        "expires_in": settings.token_minutes * 60,
    }


@app.get("/auth/me", tags=["authentication"], response_model=UserOutput)
def me(user: User = Depends(current_user)):
    return {"id": user.id, "username": user.username, "timezone": user.timezone}


@app.get("/jobs", tags=["jobs"], response_model=list[JobOutput])
def list_jobs(user: User = Depends(current_user), session: DBSession = Depends(get_session)):
    return [
        job_view(j)
        for j in session.scalars(
            select(Job).where(Job.user_id == user.id).order_by(Job.name, Job.id)
        )
    ]


@app.post("/jobs", status_code=201, tags=["jobs"], response_model=JobOutput)
def create_job(
    body: JobInput, user: User = Depends(current_user), session: DBSession = Depends(get_session)
):
    job = Job(user_id=user.id, **body.model_dump())
    session.add(job)
    session.commit()
    return job_view(job)


@app.put("/jobs/{job_id}", tags=["jobs"], response_model=JobOutput)
def update_job(
    job_id: UUID,
    body: JobInput,
    user: User = Depends(current_user),
    session: DBSession = Depends(get_session),
):
    job = owned(session, Job, job_id, user.id)
    for key, value in body.model_dump().items():
        setattr(job, key, value)
    session.commit()
    return job_view(job)


@app.get("/jobs/{job_id}/time-entries", tags=["time entries"], response_model=list[EntryOutput])
def list_entries(
    job_id: UUID, user: User = Depends(current_user), session: DBSession = Depends(get_session)
):
    owned(session, Job, job_id, user.id)
    return [
        entry_view(e)
        for e in session.scalars(
            select(TimeEntry)
            .where(TimeEntry.job_id == job_id, TimeEntry.user_id == user.id)
            .order_by(TimeEntry.started_at)
        )
    ]


@app.post(
    "/jobs/{job_id}/time-entries",
    status_code=201,
    tags=["time entries"],
    response_model=EntryOutput,
)
def create_entry(
    job_id: UUID,
    body: EntryInput,
    user: User = Depends(current_user),
    session: DBSession = Depends(get_session),
):
    owned(session, Job, job_id, user.id)
    entry = TimeEntry(job_id=job_id, user_id=user.id, **body.model_dump())
    session.add(entry)
    session.commit()
    return entry_view(entry)


@app.put(
    "/jobs/{job_id}/time-entries/{entry_id}", tags=["time entries"], response_model=EntryOutput
)
def update_entry(
    job_id: UUID,
    entry_id: UUID,
    body: EntryInput,
    user: User = Depends(current_user),
    session: DBSession = Depends(get_session),
):
    entry = owned(session, TimeEntry, entry_id, user.id)
    if entry.job_id != job_id:
        raise HTTPException(404, "Resource not found")
    for key, value in body.model_dump().items():
        setattr(entry, key, value)
    session.commit()
    return entry_view(entry)


@app.delete("/jobs/{job_id}/time-entries/{entry_id}", status_code=204, tags=["time entries"])
def delete_entry(
    job_id: UUID,
    entry_id: UUID,
    user: User = Depends(current_user),
    session: DBSession = Depends(get_session),
):
    entry = owned(session, TimeEntry, entry_id, user.id)
    if entry.job_id != job_id:
        raise HTTPException(404, "Resource not found")
    session.delete(entry)
    session.commit()
    return Response(status_code=204)


@app.post("/exports", status_code=202, tags=["exports"], response_model=ExportOutput)
def create_export(body: ExportInput, user: User = Depends(current_user)):
    """Atomically accept immutable input, task IDs and outbox intents.

    Authentication's session may already have read live data. Use a separate connection
    whose isolation level is set before its first statement so all snapshot queries
    observe one PostgreSQL MVCC snapshot. No broker calls occur in this transaction.
    """
    with engine.connect().execution_options(isolation_level="REPEATABLE READ") as connection:
        with Session(bind=connection) as session:
            owner = session.get(User, user.id)
            try:
                data = snapshot(session, owner, body.job_ids, body.start_date, body.end_date)
            except LookupError as exc:
                raise HTTPException(404, str(exc)) from exc
            request = ExportRequest(user_id=user.id, mode=body.output_mode, snapshot=data)
            session.add(request)
            session.flush()
            ids = [j["id"] for j in data["jobs"]] if body.output_mode == "separate" else [None]
            for job_id in ids:
                task = ExportTask(request_id=request.id, job_id=job_id)
                session.add(task)
                session.flush()
                session.add(OutboxMessage(task_id=task.id))
            session.commit()
            result = export_view(session, request)
    operations.labels("api", "accepted").inc()
    event("export_accepted", request_id=request.id, task_count=len(ids), user_id=user.id)
    return result


@app.get("/exports", tags=["exports"], response_model=list[ExportOutput])
def list_exports(user: User = Depends(current_user), session: DBSession = Depends(get_session)):
    requests = session.scalars(
        select(ExportRequest)
        .where(ExportRequest.user_id == user.id)
        .order_by(ExportRequest.created_at.desc())
        .limit(100)
    )
    return [export_view(session, r) for r in requests]


@app.get("/exports/{request_id}", tags=["exports"], response_model=ExportOutput)
def get_export(
    request_id: UUID, user: User = Depends(current_user), session: DBSession = Depends(get_session)
):
    return export_view(session, owned(session, ExportRequest, request_id, user.id))


@app.get("/exports/{request_id}/files/{task_id}", tags=["exports"])
def download(
    request_id: UUID,
    task_id: UUID,
    user: User = Depends(current_user),
    session: DBSession = Depends(get_session),
):
    owned(session, ExportRequest, request_id, user.id)
    task = session.get(ExportTask, task_id)
    if task is None or task.request_id != request_id:
        raise HTTPException(404, "Resource not found")
    result = session.get(ExportResult, task_id)
    if result is None:
        raise HTTPException(409, "Result is not available yet")
    return Response(
        result.content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{result.filename}"',
            "X-Content-SHA256": result.checksum,
        },
    )


def run():
    uvicorn.run("timesheet_lab.api.main:app", host="0.0.0.0", port=8000)
