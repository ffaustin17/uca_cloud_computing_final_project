"""Short-lived database sessions; callers own commit/rollback boundaries."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    connect_args={"connect_timeout": 5},
)
Session = sessionmaker(engine, expire_on_commit=False)


def get_session():
    """Roll back uncommitted work on exit; endpoints explicitly commit accepted writes."""
    with Session() as session:
        yield session
