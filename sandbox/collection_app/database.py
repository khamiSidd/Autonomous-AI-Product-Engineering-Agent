import sqlite3
from pathlib import Path


SEEDED_PAYMENTS = (
    (1, 100.0, "settled", "2026-12-10"),
    (2, 250.0, "settled", "2026-12-11"),
    (3, 40.0, "pending", "2026-12-12"),
    (4, 10.0, "reversed", "2026-12-12"),
)


def initialise_database(database_path: str | Path) -> None:
    """Create a deterministic local database for the collection sandbox."""

    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS payments (
                payment_id INTEGER PRIMARY KEY,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                payment_date TEXT NOT NULL
            )
            """
        )
        existing_count = connection.execute(
            "SELECT COUNT(*) FROM payments"
        ).fetchone()[0]
        if existing_count == 0:
            connection.executemany(
                """
                INSERT INTO payments (payment_id, amount, status, payment_date)
                VALUES (?, ?, ?, ?)
                """,
                SEEDED_PAYMENTS,
            )
        connection.commit()
