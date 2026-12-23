"""Apply an explicit target-column to source-column mapping."""

import csv
import io
import json

FIELDS = {"shipment_id", "destination", "status", "expected_delivery"}


def map_csv(data: bytes, mapping_text: str) -> bytes:
    try:
        mapping = json.loads(mapping_text)
    except (ValueError, TypeError):
        raise ValueError("Mapping must be a JSON object.") from None

    if not isinstance(mapping, dict) or set(mapping) != FIELDS:
        raise ValueError("Mapping must define all four shipment fields.")

    sources = list(mapping.values())
    if any(not isinstance(source, str) or not source for source in sources):
        raise ValueError("Each mapped source must be a nonempty column name.")
    if len(set(sources)) != len(sources):
        raise ValueError("Each source column may be mapped only once.")

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must use UTF-8 encoding.") from None

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    headers = next(reader, None)
    if not headers:
        raise ValueError("CSV must contain a header row.")
    if len(set(headers)) != len(headers):
        raise ValueError("Duplicate column names are not allowed.")

    missing = set(sources) - set(headers)
    if missing:
        raise ValueError("Mapped columns not found: " + ", ".join(sorted(missing)))

    targets = sorted(FIELDS)
    positions = [headers.index(mapping[target]) for target in targets]
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(targets)

    for record_number, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(headers):
            raise ValueError(
                f"Record {record_number}: column count does not match the header."
            )
        writer.writerow([row[position] for position in positions])

    return output.getvalue().encode("utf-8")
