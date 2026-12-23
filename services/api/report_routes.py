import csv
import json
import sqlite3
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from services.api import history
from services.api.mapping import map_csv

router = APIRouter()


@router.post("/imports/reports")
async def create_report(
    file: UploadFile = File(...),
    mapping: str | None = Form(None),
):
    # Import at request time to avoid a circular application import.
    from services.api.main import MAX_BYTES, validate_csv

    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()

    if len(data) > MAX_BYTES:
        raise HTTPException(413, "CSV exceeds the 1 MB limit.")

    try:
        canonical = map_csv(data, mapping) if mapping is not None else data
        report = validate_csv(canonical)
        if mapping is not None:
            report["mapping"] = json.loads(mapping)
            report["mapping_applied"] = True
        report["report_saved"] = True
        report["shipments_imported"] = False
    except (ValueError, csv.Error) as error:
        raise HTTPException(422, str(error)) from None

    try:
        report_id = history.save_report(report)
    except (sqlite3.Error, OSError):
        raise HTTPException(503, "Could not save the validation report.") from None

    return {"id": report_id, "report": report}


@router.get("/imports/reports")
def recent_reports(limit: int = Query(20, ge=1, le=100)):
    try:
        return {"reports": history.list_reports(limit)}
    except (sqlite3.Error, OSError):
        raise HTTPException(503, "Report history is unavailable.") from None


@router.get("/imports/reports/{report_id}")
def saved_report(report_id: UUID):
    try:
        report = history.get_report(str(report_id))
    except (sqlite3.Error, OSError):
        raise HTTPException(503, "Report history is unavailable.") from None

    if report is None:
        raise HTTPException(404, "Validation report not found.")
    return report
