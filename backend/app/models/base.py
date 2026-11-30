from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import DeclarativeBase


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_id(prefix: str = "") -> str:
    short = uuid4().hex[:10]
    return f"{prefix}-{short}" if prefix else str(uuid4())


class Base(DeclarativeBase):
    pass
