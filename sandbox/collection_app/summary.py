import sqlite3


def calculate_collection_summary(connection: sqlite3.Connection) -> dict:
    """Calculate the total successfully collected amount.

    This sample contains an intentionally seeded defect for the assignment:
    the query uses pending payments instead of settled payments. The
    investigation agent should discover the mismatch and propose a correction.
    """

    # INTENTIONAL BUG: should aggregate status = 'settled'.
    row = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0)
        FROM payments
        WHERE status = 'pending'
        """
    ).fetchone()

    return {
        "total_collected": float(row[0]),
        "currency": "INR",
        "counted_status": "pending",
    }
