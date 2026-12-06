"""Database lifecycle for investigation records.

SQLite keeps local development simple. Set DATABASE_URL to PostgreSQL before
deploying so records can be shared by a team and backed up centrally.

The engine is created on first use, not at import time. A missing or
misconfigured database must not take down endpoints that never touch it, such
as image analysis.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


CONNECT_TIMEOUT_SECONDS = 3


def _engine_options(database_url: str) -> dict:
    if database_url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}}
    return {
        "pool_pre_ping": True,
        # Without a bounded connect timeout an unreachable database blocks
        # startup indefinitely instead of failing fast.
        "connect_args": {"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    }


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        database_url = get_settings().database_url
        _engine = create_engine(database_url, **_engine_options(database_url))
    return _engine


def _session_factory_instance() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autocommit=False, autoflush=False)
    return _session_factory


def SessionLocal() -> Session:
    """Return a new session bound to the lazily created engine."""
    return _session_factory_instance()()


def create_database() -> None:
    # Imported here so SQLAlchemy receives every registered table.
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
