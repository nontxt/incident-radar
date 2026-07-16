"""Engine, session dependency and schema creation."""

from collections.abc import Iterator
from datetime import UTC, datetime

from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings


def utcnow() -> datetime:
    """Naive UTC timestamp.

    SQLite has no timezone type, so everything is stored as naive UTC and
    interpreted as UTC everywhere. Mixing aware and naive values is the usual
    way this goes wrong, so there is exactly one place that produces them.
    """
    return datetime.now(UTC).replace(tzinfo=None)


def _connect_args(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


engine: Engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args=_connect_args(settings.database_url),
)


def create_db_and_tables(bind: Engine | None = None) -> None:
    """Create every table declared by the models package."""
    from app import models  # noqa: F401  (import registers the tables)

    SQLModel.metadata.create_all(bind or engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
