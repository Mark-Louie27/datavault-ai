# DATAVAULT
**Data Acquisition & Intelligence Engine**

DATAVAULT v0.3.0: authorized data acquisition, reproducible cleaning, dataset lineage, quality analysis, and ML exports.

## Architecture
- FastAPI API deployed on Render
- GitHub Actions weekly collector (Sunday 02:17 UTC) and manual dispatch
- PostgreSQL metadata registry (Supabase-compatible)
- S3-compatible object storage (Cloudflare R2)
- Local SQLite/filesystem fallback for development only

## Features
- CSV/JSON ingestion and raw input preservation
- Allowlisted HTTPS JSON collection
- SHA-256 content fingerprints and dataset version lineage
- Data-quality checks for missingness, duplicate rows, constant columns, schema naming collisions, and numeric IQR outliers
- Reproducible seeded train/test exports

## Local setup
Windows PowerShell:
1. py -m venv .venv
2. .\\.venv\\Scripts\\Activate.ps1
3. pip install -r requirements.txt
4. Copy-Item .env.example .env
5. uvicorn app.main:app --reload

Open http://127.0.0.1:8000/docs.

## API
- POST /api/v1/datasets/ingest — upload CSV/JSON
- POST /api/v1/collect/http-json — collect an allowlisted HTTPS JSON endpoint
- GET /api/v1/datasets — list datasets
- GET /api/v1/datasets/{id}/versions — version lineage
- POST /api/v1/datasets/{id}/ml-export — reproducible train/test split
- GET /api/v1/health — public service health

Hosted dataset routes require an Authorization: Bearer YOUR_API_KEY header. Keep DATAVAULT_API_KEY private; never commit it.

## Deployment
See DEPLOYMENT.md for Render, Supabase Postgres, Cloudflare R2, GitHub Actions secrets, and weekly schedule setup.

Set DATAVAULT_ALLOWED_SOURCE_HOSTS to exact approved hostnames before collection. Remote collection accepts HTTPS JSON only and rejects redirects. Collect only data you are authorized to access; respect licenses, terms, privacy obligations, and rate limits. Random row splits are not suitable for every time-series or grouped dataset.

Hosted mode requires DATAVAULT_DATABASE_URL and all DATAVAULT_R2_* settings. Local mode falls back to SQLite and local files when hosted settings are omitted.

MIT License. See LICENSE.
