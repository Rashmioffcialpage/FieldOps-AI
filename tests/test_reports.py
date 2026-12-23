from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from services.api import history, main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(history, "DB_PATH", tmp_path / "reports.sqlite3")

    def forbidden(headers):
        raise AssertionError("Report operations must not call Gemini.")

    monkeypatch.setattr(main, "suggest_mapping", forbidden)
    with TestClient(main.app) as client:
        yield client


def test_save_and_reopen_report(client):
    response = client.post(
        "/imports/reports",
        files={
            "file": (
                "shipments.csv",
                b"shipment_id,destination,status,expected_delivery\n"
                b"S1,Boston,pending,2026-12-28\n",
                "text/csv",
            )
        },
    )
    assert response.status_code == 200
    saved = response.json()
    assert saved["report"]["accepted_count"] == 1
    assert saved["report"]["report_saved"] is True
    assert saved["report"]["shipments_imported"] is False

    reopened = client.get("/imports/reports/" + saved["id"])
    assert reopened.status_code == 200
    assert reopened.json()["report"] == saved["report"]

    rows = client.get("/imports/reports").json()["reports"]
    assert rows[0]["id"] == saved["id"]


def test_unknown_report(client):
    assert client.get(f"/imports/reports/{uuid4()}").status_code == 404


def test_invalid_upload_is_not_saved(client):
    response = client.post(
        "/imports/reports",
        files={"file": ("bad.csv", b"id\nS1\n", "text/csv")},
    )
    assert response.status_code == 422
    assert client.get("/imports/reports").json()["reports"] == []


def test_history_limit_is_bounded(client):
    assert client.get("/imports/reports?limit=101").status_code == 422
