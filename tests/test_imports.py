from fastapi.testclient import TestClient

from services.api.main import app

client = TestClient(app)
HEADER = "shipment_id,destination,status,expected_delivery\n"


def upload(text):
    return client.post(
        "/imports/validate",
        files={"file": ("shipments.csv", text.encode(), "text/csv")},
    )


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_valid_shipment():
    response = upload(HEADER + "S1,Boston,in_transit,2026-12-28\n")
    assert response.status_code == 200
    assert response.json()["accepted_count"] == 1
    assert response.json()["persisted"] is False


def test_invalid_rows_report_reasons():
    response = upload(
        HEADER
        + "S1,Boston,teleported,2026-12-28\n"
        + "S2,,pending,invalid\n"
    )
    body = response.json()
    assert body["rejected_count"] == 2
    assert "Unsupported shipment status." in body["rejected"][0]["errors"]
    assert "destination is required." in body["rejected"][1]["errors"]


def test_duplicate_shipment():
    response = upload(
        HEADER
        + "S1,Boston,pending,2026-12-28\n"
        + "S1,Austin,pending,2026-12-29\n"
    )
    assert response.json()["accepted_count"] == 1
    assert response.json()["rejected_count"] == 1


def test_missing_columns():
    assert upload("shipment_id\nS1\n").status_code == 422


def test_duplicate_headers():
    assert upload(HEADER.rstrip() + ",status\n").status_code == 422


def test_bad_column_count():
    body = upload(HEADER + "S1,Boston\n").json()
    assert body["rejected_count"] == 1


def test_noncanonical_date():
    body = upload(HEADER + "S1,Boston,pending,20261228\n").json()
    assert body["rejected_count"] == 1


def test_header_only():
    assert upload(HEADER).status_code == 422


def test_oversized_upload():
    response = client.post(
        "/imports/validate",
        files={"file": ("large.csv", b"x" * 1_000_001, "text/csv")},
    )
    assert response.status_code == 413
