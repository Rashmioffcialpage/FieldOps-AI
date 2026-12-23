import pytest
from pydantic import ValidationError

from services.api.suggestions import (
    MappingProposal,
    extract_headers,
    validate_proposal,
)


def proposal(**changes):
    mapping = {
        "shipment_id": "tracking_number",
        "destination": "delivery_city",
        "status": "delivery_state",
        "expected_delivery": "eta",
    }
    mapping.update(changes)
    return MappingProposal(
        mapping=mapping,
        explanation="Suggested from column names; human review is required.",
    )


HEADERS = ["tracking_number", "delivery_city", "delivery_state", "eta"]


def test_supported_mapping():
    result = validate_proposal(proposal(), HEADERS)
    assert result.mapping.shipment_id == "tracking_number"


def test_uncertain_match_can_remain_unmapped():
    result = validate_proposal(proposal(status=None), HEADERS)
    assert result.mapping.status is None


def test_invented_column_is_rejected():
    with pytest.raises(ValueError, match="nonexistent"):
        validate_proposal(proposal(status="invented"), HEADERS)


def test_reused_column_is_rejected():
    with pytest.raises(ValueError, match="reuses"):
        validate_proposal(proposal(status="eta"), HEADERS)


def test_unexpected_output_fields_are_rejected():
    data = proposal().model_dump()
    data["execute_code"] = "anything"
    with pytest.raises(ValidationError):
        MappingProposal.model_validate(data)


def test_headers_are_extracted_without_returning_row_values():
    data = b"tracking_number,eta\nPRIVATE-SHIPMENT,2026-12-28\n"
    assert extract_headers(data) == ["tracking_number", "eta"]


@pytest.mark.parametrize("data", [
    b"",
    b"id,id\n",
    b"id, \n",
    b"\xff",
])
def test_invalid_headers(data):
    with pytest.raises(ValueError):
        extract_headers(data)
