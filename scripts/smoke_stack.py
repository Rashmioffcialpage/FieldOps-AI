"""Check Docker validation and report storage without Gemini."""

import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = os.environ.get(
    "FIELDOPS_SMOKE_URL", "http://127.0.0.1:5177"
).rstrip("/")
ROOT = Path(__file__).resolve().parents[1]


def get(path):
    with urlopen(BASE + path, timeout=20) as response:
        return json.load(response)


def main():
    with urlopen(BASE + "/", timeout=20) as response:
        assert 'id="root"' in response.read().decode()
    assert get("/api/health")["status"] == "ok"
    print("PASS — Frontend and API proxy")

    boundary = "fieldops-" + uuid4().hex
    data = (ROOT / "fixtures/shipments.csv").read_bytes()
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="shipments.csv"\r\n'
        "Content-Type: text/csv\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()

    request = Request(
        BASE + "/api/imports/reports",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urlopen(request, timeout=20) as response:
        saved = json.load(response)

    report = saved["report"]
    assert report["accepted_count"] == 2
    assert report["rejected_count"] == 4
    assert report["shipments_imported"] is False
    print("PASS — Validation and report saving")

    reopened = get("/api/imports/reports/" + saved["id"])
    assert reopened["report"] == report
    rows = get("/api/imports/reports")["reports"]
    assert saved["id"] in {row["id"] for row in rows}
    print("PASS — Report history and exact saved result")
    print("No Gemini request was made. One synthetic report was saved.")


if __name__ == "__main__":
    main()
