import logging
from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger("nexora.database")


def _build_engine(url: str) -> Engine:
    # SQLite requires check_same_thread=False when FastAPI serves requests across threads.
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


def init_engine(
    primary_url: str | None = None,
    fallback_url: str | None = None,
) -> tuple[Engine, str]:
    settings = get_settings()
    target_url = primary_url or settings.database_url
    sqlite_url = fallback_url or settings.sqlite_fallback_url

    try:
        engine = _build_engine(target_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        backend_name = "sqlite" if target_url.startswith("sqlite") else "postgresql"
        return engine, backend_name
    except (SQLAlchemyError, ImportError) as exc:
        if target_url.startswith("sqlite"):
            raise
        logger.warning("Primary DB unavailable (%s); falling back to local SQLite.", exc)
        fallback_engine = _build_engine(sqlite_url)
        with fallback_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return fallback_engine, "sqlite_fallback"


engine, active_db_backend = init_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def check_database_health() -> tuple[bool, str]:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, active_db_backend
    except SQLAlchemyError as exc:
        logger.error("Database health check failed: %s", exc)
        return False, active_db_backend
