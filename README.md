# DATAVAULT

**Data Acquisition & Intelligence Engine**

DATAVAULT is an extensible, quality-first data platform for collecting, preserving, validating, cleaning, cataloguing, and preparing datasets for analytics and machine learning.

## Mission

Turn data from approved sources into traceable, reproducible, ML-ready datasets.

## MVP capabilities

- Upload CSV and JSON datasets through a FastAPI endpoint
- Preserve original uploads in `data/raw/`
- Generate processed CSV files and quality reports
- Remove duplicate rows while reporting missing values
- Register dataset metadata in SQLite
- List ingested datasets through the API

## Quick start

Requires Python 3.12+.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive API.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Project information |
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/datasets/ingest` | Upload CSV or JSON |
| GET | `/api/v1/datasets` | List registered datasets |

## Project structure

```text
app/
  api/          # FastAPI routes
  core/         # Configuration
  services/     # Ingestion and processing
  storage/      # Dataset registry
data/
  raw/          # Immutable source uploads
  processed/    # Cleaned datasets and reports
tests/
```

## Development principles

1. Preserve raw source data; never overwrite originals.
2. Make transformations explicit and reproducible.
3. Report data quality rather than silently guessing values.
4. Track source, timestamps, file hashes, and processing metadata.
5. Collect only data you are authorized to access; respect privacy, source terms, robots policies, rate limits, and applicable laws.

## Roadmap

- [x] CSV/JSON upload and raw-file preservation
- [x] Basic quality checks and duplicate removal
- [x] SQLite dataset registry
- [ ] API and database connectors
- [ ] Scheduled collection jobs
- [ ] Schema contracts and advanced validation
- [ ] Dataset versioning and lineage
- [ ] Monitoring, metrics, and alerting
- [ ] ML export and training-pipeline integration

## Status

Early development — interfaces and storage formats may evolve.
