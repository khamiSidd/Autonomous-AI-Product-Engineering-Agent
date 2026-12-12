import logging
import sqlite3
from pathlib import Path

from fastapi import FastAPI

from sandbox.collection_app.database import initialise_database
from sandbox.collection_app.summary import calculate_collection_summary


def create_app(
    database_path: str | Path,
    log_path: str | Path,
) -> FastAPI:
    """Create an isolated collection demo app with explicit local resources."""

    database_path = Path(database_path)
    log_path = Path(log_path)
    initialise_database(database_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(f"collection_sandbox.{database_path.resolve()}")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not any(
        isinstance(handler, logging.FileHandler)
        and Path(handler.baseFilename) == log_path.resolve()
        for handler in logger.handlers
    ):
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)

    app = FastAPI(title="Collection Management Sandbox", version="0.1.0")

    @app.get("/api/collections/summary")
    def get_collection_summary() -> dict:
        with sqlite3.connect(database_path) as connection:
            result = calculate_collection_summary(connection)
        logger.info(
            "GET /api/collections/summary total_collected=%s counted_status=%s",
            result["total_collected"],
            result["counted_status"],
        )
        return result

    return app
