from fastapi.testclient import TestClient

from services.api import main


def test_only_headers_reach_suggestion_service(monkeypatch):
    received = []

    def fake_suggest(headers):
        received.append(headers)
        return {"requires_review": True, "persisted": False}

    monkeypatch.setattr(main, "suggest_mapping", fake_suggest)

    with TestClient(main.app) as client:
        response = client.post(
            "/imports/suggest-mapping",
            files={
                "file": (
                    "customer.csv",
                    b"tracking_number,eta\nPRIVATE-ID,2026-12-28\n",
                    "text/csv",
                )
            },
        )

    assert response.status_code == 200
    assert received == [["tracking_number", "eta"]]
    assert response.json()["requires_review"] is True


def test_invalid_headers_do_not_call_gemini(monkeypatch):
    def forbidden_call(headers):
        raise AssertionError("Gemini must not be called.")

    monkeypatch.setattr(main, "suggest_mapping", forbidden_call)

    with TestClient(main.app) as client:
        response = client.post(
            "/imports/suggest-mapping",
            files={"file": ("bad.csv", b"id,id\n", "text/csv")},
        )

    assert response.status_code == 422
