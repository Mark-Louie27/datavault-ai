# DATAVAULT
**Data Acquisition & Intelligence Engine**

DATAVAULT v0.2.0: authorized data acquisition, reproducible cleaning, dataset lineage, quality analysis, and ML exports.

## Features
- CSV/JSON ingestion and immutable raw preservation
- Allowlisted HTTPS JSON API collection (disabled until configured)
- SHA-256 content fingerprints and SQLite dataset version lineage
- Data quality checks for missingness, duplicate rows, constant columns, schema naming collisions, and numeric IQR outliers
- Reproducible seeded train/test exports

## Setup
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs.

## API
- `POST /api/v1/datasets/ingest` — upload CSV/JSON
- `POST /api/v1/collect/http-json` — collect from an allowlisted HTTPS JSON endpoint
- `GET /api/v1/datasets` — list datasets
- `GET /api/v1/datasets/{id}/versions` — version lineage
- `POST /api/v1/datasets/{id}/ml-export` — reproducible train/test split

Set `DATAVAULT_ALLOWED_SOURCE_HOSTS` to exact approved hostnames before using the remote collector. Only HTTPS is accepted; redirects are disabled. Collect only data you are authorized to access and respect API terms, privacy obligations, rate limits, licenses, and applicable law. Random row splits are not appropriate for every time-series or grouped dataset.

MIT License. See `LICENSE`.
