from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy import inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from backend.app.core.config import settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""


def _build_engine():
    url = settings.database_url
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if url.startswith("sqlite:///") and ":memory:" not in url:
            database_path = url.removeprefix("sqlite:///").split("?", 1)[0]
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(url, **kwargs)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    """Create tables for the current prototype schema."""

    # Import models so they are registered with Base.metadata before create_all.
    from backend.app.database import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Add the optional owner column to existing local databases.
    issue_columns = {column["name"] for column in inspect(engine).get_columns("issues")}
    if "created_by" not in issue_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE issues ADD COLUMN created_by VARCHAR(36)"))
