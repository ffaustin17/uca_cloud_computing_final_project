"""Integration tests require a deliberately named disposable PostgreSQL database."""

import os

import pytest

os.environ.setdefault("JWT_SECRET", "test-only-key-not-for-deployment-0123456789")
if os.getenv("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
os.environ["EXPORT_QUEUE"] = "exports.test"
if os.getenv("TEST_AMQP_URL"):
    os.environ["AMQP_URL"] = os.environ["TEST_AMQP_URL"]


@pytest.fixture
def database():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to an isolated database ending in _test")
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text
    from sqlalchemy.engine import make_url

    from timesheet_lab.shared.db import engine
    from timesheet_lab.shared.models import Base

    if not make_url(url).database.endswith("_test"):
        pytest.fail("Refusing to reset a database without the _test suffix")
    command.upgrade(Config("alembic.ini"), "head")
    with engine.begin() as connection:
        names = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
        connection.execute(text(f"TRUNCATE {names} CASCADE"))
    yield


@pytest.fixture
def client(database):
    from fastapi.testclient import TestClient

    from timesheet_lab.api.main import app

    with TestClient(app) as client:
        yield client


@pytest.fixture
def broker(database):
    from timesheet_lab.shared.broker import connect, topology
    from timesheet_lab.shared.config import settings

    connection = connect()
    channel = connection.channel()
    topology(channel)
    channel.queue_purge(settings.queue)
    channel.queue_purge(f"{settings.queue}.dead")
    channel.confirm_delivery()
    yield channel
    if connection.is_open:
        connection.close()
