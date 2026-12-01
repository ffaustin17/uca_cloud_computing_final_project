"""Initial relational schema.

Revision ID: 0001
Revises: None
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create explicit historical DDL; never import evolving live model metadata here."""
    uuid = sa.Uuid()
    stamp = sa.DateTime(timezone=True)
    op.create_table("users", sa.Column("id", uuid, primary_key=True),
                    sa.Column("username", sa.String(64), nullable=False, unique=True),
                    sa.Column("email", sa.String(254), nullable=False),
                    sa.Column("password_hash", sa.Text(), nullable=False),
                    sa.Column("timezone", sa.String(64), nullable=False),
                    sa.Column("created_at", stamp, nullable=False))
    op.create_table("jobs", sa.Column("id", uuid, primary_key=True),
                    sa.Column("user_id", uuid, sa.ForeignKey("users.id"), nullable=False),
                    sa.Column("name", sa.String(120), nullable=False),
                    sa.Column("position", sa.String(120), nullable=False),
                    sa.Column("start_date", sa.Date(), nullable=True),
                    sa.Column("description", sa.Text(), nullable=False),
                    sa.Column("archived", sa.Boolean(), nullable=False),
                    sa.UniqueConstraint("id", "user_id"))
    op.create_index("ix_jobs_user_id", "jobs", ["user_id"])
    op.create_table("time_entries", sa.Column("id", uuid, primary_key=True),
                    sa.Column("user_id", uuid, sa.ForeignKey("users.id"), nullable=False),
                    sa.Column("job_id", uuid, nullable=False),
                    sa.Column("started_at", stamp, nullable=False),
                    sa.Column("ended_at", stamp, nullable=False),
                    sa.Column("notes", sa.Text(), nullable=False),
                    sa.ForeignKeyConstraint(["job_id", "user_id"], ["jobs.id", "jobs.user_id"]),
                    sa.CheckConstraint("ended_at > started_at", name="positive_time_interval"))
    op.create_index("ix_entry_owner_job_start", "time_entries", ["user_id", "job_id", "started_at"])
    op.create_table("export_requests", sa.Column("id", uuid, primary_key=True),
                    sa.Column("user_id", uuid, sa.ForeignKey("users.id"), nullable=False),
                    sa.Column("mode", sa.String(16), nullable=False),
                    sa.Column("snapshot", postgresql.JSONB(), nullable=False),
                    sa.Column("created_at", stamp, nullable=False),
                    sa.CheckConstraint("mode IN ('separate', 'consolidated')"))
    op.create_index("ix_export_requests_user_id", "export_requests", ["user_id"])
    op.create_table("export_tasks", sa.Column("id", uuid, primary_key=True),
                    sa.Column("request_id", uuid, sa.ForeignKey("export_requests.id"), nullable=False),
                    sa.Column("job_id", sa.String(36)),
                    sa.Column("status", sa.String(16), nullable=False),
                    sa.Column("attempts", sa.Integer(), nullable=False),
                    sa.Column("last_error", sa.Text()), sa.Column("created_at", stamp, nullable=False),
                    sa.Column("started_at", stamp), sa.Column("completed_at", stamp),
                    sa.Column("crash_after_commit", sa.Boolean(), nullable=False),
                    sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed')"))
    op.create_index("ix_export_tasks_request_id", "export_tasks", ["request_id"])
    op.create_table("outbox_messages", sa.Column("id", uuid, primary_key=True),
                    sa.Column("task_id", uuid, sa.ForeignKey("export_tasks.id"), nullable=False, unique=True),
                    sa.Column("created_at", stamp, nullable=False), sa.Column("published_at", stamp),
                    sa.Column("attempts", sa.Integer(), nullable=False),
                    sa.Column("last_error", sa.Text()),
                    sa.Column("next_attempt_at", stamp, nullable=False))
    op.create_table("export_results", sa.Column("task_id", uuid, sa.ForeignKey("export_tasks.id"), primary_key=True),
                    sa.Column("filename", sa.String(160), nullable=False),
                    sa.Column("content", sa.LargeBinary(), nullable=False),
                    sa.Column("checksum", sa.String(64), nullable=False),
                    sa.Column("row_count", sa.Integer(), nullable=False))


def downgrade():
    for table in ("export_results", "outbox_messages", "export_tasks", "export_requests",
                  "time_entries", "jobs", "users"):
        op.drop_table(table)
