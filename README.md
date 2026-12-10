# DATAVAULT
**Data Acquisition & Intelligence Engine**

DATAVAULT v0.4.0: authorized data acquisition, reproducible cleaning, dataset lineage, quality analysis, and ML exports.

## Architecture
- FastAPI API deployed on Render
- GitHub Actions weekly collector (Sunday 02:17 UTC) and manual dispatch
- Supabase PostgreSQL or Neon PostgreSQL for dataset metadata and version registry (connect one primary database)
- Supabase Storage, Cloudflare R2, Backblaze B2, or another validated S3-compatible service for dataset objects
- Provider-neutral S3 adapter; provider credentials are required before hosted use
- See [STORAGE_PROVIDERS.md](STORAGE_PROVIDERS.md) for provider compatibility and setup notes
- Private GitHub dataset repository: [datavault-datasets](https://github.com/Mark-Louie27/datavault-datasets) for curated, manageable CSVs, manifests, schemas, and documentation
- Local SQLite/filesystem fallback for development only

## Data preservation
- Original raw input is stored before transformation.
- Cleaned CSV, quality report, and JSON manifest are stored as separate objects.
- SHA-256 fingerprints identify source and artifact content.
- Remote uploads are verified by object size and SHA-256 metadata.
- UUID-based object keys preserve prior ingestions instead of overwriting them.
- Dataset and version metadata are registered in PostgreSQL.
- Scheduled collection fails visibly when no sources are configured or any source fails.

## Training and dataset publishing
Training workflows can use:
- the DATAVAULT API through `DataVaultClient`;
- the private GitHub dataset repository through `GitHubDatasetClient`.

The GitHub reader verifies manifest identity, SHA-256, and byte size. The separate `GitHubDatasetPublisher` publishes immutable GitHub dataset versions with artifacts, manifest, and catalog in one commit. Use a read-only token for training and a separate write-scoped token only for trusted publishing. See [GITHUB_DATASET_ACCESS.md](GITHUB_DATASET_ACCESS.md), [GITHUB_DATASET_PUBLISHING.md](GITHUB_DATASET_PUBLISHING.md), and [TRAINING_DATA_ACCESS.md](TRAINING_DATA_ACCESS.md).

Large datasets belong in object storage, not Git history. Pin dataset versions for reproducible experiments. Training code does not need direct database or bucket credentials.

## Local setup
Windows PowerShell:
1. `py -m venv .venv`
2. ` .\.venv\Scripts\Activate.ps1`
3. `pip install -r requirements.txt`
4. `Copy-Item .env.example .env`
5. `uvicorn app.main:app --reload`

Open http://127.0.0.1:8000/docs.

## API
- POST /api/v1/datasets/ingest — upload CSV/JSON
- POST /api/v1/collect/http-json — collect an allowlisted HTTPS JSON endpoint
- GET /api/v1/datasets — list datasets
- GET /api/v1/datasets/{id}/versions — version lineage
- GET /api/v1/datasets/{id}/download — download cleaned CSV for training
- POST /api/v1/datasets/{id}/ml-export — reproducible train/test split
- GET /api/v1/health — public service health

Hosted dataset routes require an Authorization: Bearer YOUR_API_KEY header. Keep DATAVAULT_API_KEY private; never commit it.

## Deployment and operations
See [DEPLOYMENT.md](DEPLOYMENT.md), [STORAGE_PROVIDERS.md](STORAGE_PROVIDERS.md), [BACKUP_AND_RECOVERY.md](BACKUP_AND_RECOVERY.md), and [WEEKEND_CLOUD_SETUP.md](WEEKEND_CLOUD_SETUP.md). The weekend runbook covers real provider account setup, secrets, manual verification, and restore drills.

Set DATAVAULT_ALLOWED_SOURCE_HOSTS to exact approved hostnames before collection. Remote collection accepts HTTPS JSON only and rejects redirects. Collect only data you are authorized to access; respect licenses, terms, privacy obligations, and rate limits. Random row splits are not suitable for every time-series or grouped dataset.

Hosted scheduled collection requires DATAVAULT_DATABASE_URL and DATAVAULT_STORAGE_* settings. Existing DATAVAULT_R2_* settings remain supported. Local mode falls back to SQLite and local files when hosted settings are omitted.

MIT License. See LICENSE.
