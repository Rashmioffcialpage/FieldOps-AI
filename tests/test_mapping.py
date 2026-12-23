import json

import pytest
from fastapi.testclient import TestClient

from services.api.main import app
from services.api.mapping import map_csv

MAPPING = {
    "shipment_id": "tracking_number",
    "destination": "delivery_city",
    "status": "delivery_state",
    "expected_delivery": "eta",
}
DATA = (
    b"tracking_number,delivery_city,delivery_state,eta\n"
    b"C1,Boston,in_transit,2026-12-28\n"
    b"C2,Austin,teleported,2026-12-29\n"
)


def test_mapped_validation_preserves_values_and_reports_errors():
    with TestClient(app) as client:
        response = client.post(
            "/imports/validate-mapped",
            files={"file": ("customer.csv", DATA, "text/csv")},
            data={"mapping": json.dumps(MAPPING)},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["accepted_count"] == 1
    assert body["rejected_count"] == 1
    assert body["accepted"][0]["shipment"]["shipment_id"] == "C1"
    assert body["accepted"][0]["shipment"]["destination"] == "Boston"
    assert body["rejected"][0]["row"] == 3
    assert body["persisted"] is False


@pytest.mark.parametrize("mapping", [
    {},
    {**MAPPING, "status": "missing_column"},
    {**MAPPING, "status": "eta"},
    {**MAPPING, "status": ["delivery_state"]},
])
def test_invalid_mappings_are_rejected(mapping):
    with pytest.raises(ValueError):
        map_csv(DATA, json.dumps(mapping))


def test_malformed_mapping_json():
    with pytest.raises(ValueError):
        map_csv(DATA, "{broken")


def test_mapping_does_not_hide_malformed_records():
    with pytest.raises(ValueError, match="column count"):
        map_csv(DATA + b"C3,Boston\n", json.dumps(MAPPING))
