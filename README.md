# FieldOps AI

[![CI](https://github.com/Rashmioffcialpage/FieldOps-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Rashmioffcialpage/FieldOps-AI/actions/workflows/ci.yml)

Validate shipment CSV files, review Gemini-assisted column mappings,
and reopen saved validation reports.

## What it does

- Validates required fields, shipment statuses, dates, and duplicate identifiers.
- Maps customer column names to a canonical shipment schema.
- Suggests mappings with Gemini using column names only.
- Leaves uncertain suggestions blank for human review.
- Rejects suggestions referencing nonexistent or reused columns.
- Saves validation reports in local SQLite storage.
- Reopens reports without another Gemini request.

## Architecture

React/TypeScript → Vite development proxy → FastAPI → CSV validation and SQLite.

Gemini proposes column mappings. Users review the mappings before
deterministic validation. The model does not edit shipment values.

## Local setup

Requires Python 3.12 and Node.js 24.

```bash
git clone https://github.com/Rashmioffcialpage/FieldOps-AI.git
cd FieldOps-AI

python3.12 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt

npm --prefix apps/web ci
```

### Terminal 1: API

From the repository root:

```bash
./.venv/bin/python -m uvicorn services.api.main:app   --host 127.0.0.1 --port 8040
```

Leave this terminal running.

### Terminal 2: frontend

From the repository root:

```bash
npm --prefix apps/web run dev
```

Open http://127.0.0.1:5176.
API documentation: http://127.0.0.1:8040/docs.

## Try the sample files

Upload `fixtures/shipments.csv` for canonical validation:
2 accepted rows and 4 rejected rows.

Upload `fixtures/customer_shipments.csv` and enable column mapping:

| Shipment field | Source column |
| --- | --- |
| shipment_id | tracking_number |
| destination | delivery_city |
| status | delivery_state |
| expected_delivery | eta |

These mappings produce 2 accepted rows and 1 rejected row.

## Optional Gemini suggestions

Configure your key locally:

```bash
./.venv/bin/python scripts/configure_gemini.py
```

Clicking **Suggest mappings with Gemini** uploads the CSV to the local
API. Only its column names are sent to Gemini, along with mapping
instructions and the output schema. Header text may itself contain
sensitive information; use synthetic examples for this demo.

Suggestions consume provider quota. Uncertain matches can remain blank.
For the sample, `delivery_state` is ambiguous from its name alone:
review the file and enter that source column for shipment status.

Never commit `.env` or an API key.

## Saved reports

**Validate and save selected file** revalidates the selected CSV using
the current mappings, then stores the report in
`storage/fieldops.sqlite3`.

Saved reports contain accepted shipment values, rejected-record reasons,
and the applied mapping when supplied. They do not retain the original
CSV file or the Gemini explanation and usage.

Opening history does not call Gemini. Saving a report does not import
shipments into an operational system.

## Checks

```bash
./.venv/bin/python -m pytest -q
npm --prefix apps/web run build
```

GitHub Actions runs Python tests and the frontend build.
Automated tests use a fake suggestion service and require no Gemini key.
They do not establish live model mapping accuracy.

## Limits

- Local, unauthenticated development demo; no account or tenant isolation.
- UTF-8 CSV input, up to 1 MB.
- Mapping suggestions use headers only, with at most 100 columns.
- No automatic status normalization, date conversion, or value repair.
- Accepted rows pass the implemented checks; this does not establish
  business correctness.
- Validation record numbers count CSV records, including the header.
- No production logistics integration or operational shipment writes.
- Vite provides the development proxy; Docker uses Nginx to serve the frontend and proxy API requests. Public hosting is not configured.

## Screenshots

### Column mapping review

![Shipment column mapping interface](docs/images/mapping-review.png)

### Saved validation reports

![Saved validation report interface](docs/images/saved-report.png)

## Docker setup

Requires Docker Desktop with its engine running.

### Validation and saved reports

```bash
docker compose -p fieldops-demo -f compose.yaml up -d --build --wait
```

Open http://localhost:5177.

The API is available at http://localhost:8041/docs.
No Gemini key is required for validation or saved reports.

### Optional Gemini suggestions

Configure your local credentials:

```bash
python scripts/configure_gemini.py
```

Then start with the Gemini override:

```bash
docker compose -p fieldops-demo -f compose.yaml -f compose.gemini.yaml up -d --build --wait
```

The API receives credentials at runtime. The `.env` file is excluded
from Git and Docker builds. Suggestion requests consume Gemini quota.

### Storage and shutdown

Docker reports use the `report-data` named volume, separate from the
local Python application's database. Reports survive API container
replacement.

Stop the stack while preserving reports:

```bash
docker compose -p fieldops-demo -f compose.yaml down
```

Adding `--volumes` deletes the stack's saved report data.

### Integration checks

With the stack running:

```bash
python scripts/smoke_stack.py
```

This saves one synthetic report and checks frontend HTML, API proxying,
validation, and saved history without Gemini requests.

The Docker integration workflow also verifies report persistence after
replacing the API container. It does not automate browser interactions
or evaluate live Gemini mapping quality.

Docker provides a reproducible local runtime. Authentication, tenant
isolation, and production logistics integrations are not implemented.
