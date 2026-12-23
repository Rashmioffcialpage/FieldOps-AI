"""Validate mapping proposals before presenting them for human review."""

import csv
import io

from pydantic import BaseModel, ConfigDict, Field

TARGET_FIELDS = (
    "shipment_id",
    "destination",
    "status",
    "expected_delivery",
)


class SuggestedMapping(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    shipment_id: str | None
    destination: str | None
    status: str | None
    expected_delivery: str | None


class MappingProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    mapping: SuggestedMapping
    explanation: str = Field(min_length=1, max_length=1500)


def extract_headers(data: bytes) -> list[str]:
    if len(data) > 1_000_000:
        raise ValueError("CSV exceeds the 1 MB limit.")

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must use UTF-8 encoding.") from None

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    headers = next(reader, None)

    if not headers or any(not header.strip() for header in headers):
        raise ValueError("CSV requires nonempty column names.")
    if len(headers) > 100:
        raise ValueError("CSV supports at most 100 columns.")
    if any(len(header) > 200 for header in headers):
        raise ValueError("Column names must not exceed 200 characters.")
    if len(set(headers)) != len(headers):
        raise ValueError("Duplicate column names are not allowed.")

    return headers


def validate_proposal(
    proposal: MappingProposal, headers: list[str]
) -> MappingProposal:
    selected = [
        source
        for source in proposal.mapping.model_dump().values()
        if source is not None
    ]

    if any(source not in headers for source in selected):
        raise ValueError("Proposal references a nonexistent source column.")
    if len(set(selected)) != len(selected):
        raise ValueError("Proposal reuses a source column.")

    return proposal
