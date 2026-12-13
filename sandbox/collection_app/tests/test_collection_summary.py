import sqlite3

from fastapi.testclient import TestClient

from sandbox.collection_app.app import create_app
from sandbox.collection_app.database import initialise_database
from sandbox.collection_app.summary import calculate_collection_summary


def test_collection_summary_counts_settled_payments(tmp_path):
    database_path = tmp_path / "collections.db"
    log_path = tmp_path / "collection.log"
    initialise_database(database_path)

    with sqlite3.connect(database_path) as connection:
        result = calculate_collection_summary(connection)

    # Settled records are 100 + 250. Pending and reversed amounts are excluded.
    assert result["total_collected"] == 350.0
    assert result["counted_status"] == "settled"


def test_collection_summary_api_returns_expected_total(tmp_path):
    app = create_app(
        database_path=tmp_path / "api.db",
        log_path=tmp_path / "api.log",
    )
    with TestClient(app) as client:
        response = client.get("/api/collections/summary")

    assert response.status_code == 200
    assert response.json()["total_collected"] == 350.0
    assert response.json()["counted_status"] == "settled"
