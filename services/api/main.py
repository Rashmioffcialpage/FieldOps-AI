import csv
import io
from datetime import date

from fastapi import FastAPI, File, HTTPException, UploadFile

app = FastAPI(title="FieldOps AI", version="0.1.0")

MAX_BYTES = 1_000_000
REQUIRED = {"shipment_id", "destination", "status", "expected_delivery"}
STATUSES = {"pending", "in_transit", "delivered", "delayed"}


def validate_csv(data: bytes) -> dict:
    if len(data) > MAX_BYTES:
        raise ValueError("CSV exceeds the 1 MB limit.")

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must use UTF-8 encoding.") from None

    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    headers = reader.fieldnames
    if not headers:
        raise ValueError("CSV must contain a header row.")
    if len(headers) != len(set(headers)):
        raise ValueError("Duplicate column names are not allowed.")

    missing = REQUIRED - set(headers)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))

    accepted = []
    rejected = []
    seen = set()

    for row_number, row in enumerate(reader, start=2):
        errors = []

        if None in row or any(value is None for value in row.values()):
            rejected.append({
                "row": row_number,
                "errors": ["Column count does not match the header."],
            })
            continue

        clean = {key: value.strip() for key, value in row.items()}

        for field in sorted(REQUIRED):
            if not clean[field]:
                errors.append(f"{field} is required.")

        shipment_id = clean["shipment_id"]
        if shipment_id:
            if shipment_id in seen:
                errors.append("Duplicate shipment_id within this file.")
            seen.add(shipment_id)

        if clean["status"] and clean["status"] not in STATUSES:
            errors.append("Unsupported shipment status.")

        delivery_date = clean["expected_delivery"]
        if delivery_date:
            try:
                parsed = date.fromisoformat(delivery_date)
                if parsed.isoformat() != delivery_date:
                    raise ValueError
            except ValueError:
                errors.append("expected_delivery must use YYYY-MM-DD.")

        if errors:
            rejected.append({"row": row_number, "errors": errors})
        else:
            accepted.append({
                "row": row_number,
                "shipment": {field: clean[field] for field in sorted(REQUIRED)},
            })

    if not accepted and not rejected:
        raise ValueError("CSV must contain at least one shipment.")

    return {
        "source": "uploaded_csv",
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
        "persisted": False,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/imports/validate")
async def validate_import(file: UploadFile = File(...)):
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()

    if len(data) > MAX_BYTES:
        raise HTTPException(413, "CSV exceeds the 1 MB limit.")

    try:
        return validate_csv(data)
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from None


from fastapi import Form
from services.api.mapping import map_csv


@app.post("/imports/validate-mapped")
async def validate_mapped_import(
    file: UploadFile = File(...),
    mapping: str = Form(...),
):
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()

    if len(data) > MAX_BYTES:
        raise HTTPException(413, "CSV exceeds the 1 MB limit.")

    try:
        canonical = map_csv(data, mapping)
        result = validate_csv(canonical)
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from None

    result["mapping_applied"] = True
    result["mapping"] = __import__("json").loads(mapping)
    return result


from starlette.concurrency import run_in_threadpool
from services.api.llm import SuggestionError, suggest_mapping
from services.api.suggestions import extract_headers


@app.post("/imports/suggest-mapping")
async def suggest_import_mapping(file: UploadFile = File(...)):
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()

    if len(data) > MAX_BYTES:
        raise HTTPException(413, "CSV exceeds the 1 MB limit.")

    try:
        headers = extract_headers(data)
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from None

    try:
        return await run_in_threadpool(suggest_mapping, headers)
    except SuggestionError as error:
        raise HTTPException(502, str(error)) from None


from services.api.report_routes import router as report_router

app.include_router(report_router)
