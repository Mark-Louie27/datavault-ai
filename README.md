# DATAVAULT
**Data Acquisition & Intelligence Engine**

DATAVAULT v0.4.0: authorized data acquisition, reproducible cleaning, dataset lineage, quality analysis, and ML exports.

## Architecture
- FastAPI API deployed on Render
- GitHub Actions weekly collector (Sunday 02:17 UTC) and manual dispatch
- Supabase PostgreSQL Free for dataset metadata and version registry
- Supabase Storage Free (S3-compatible) for raw, cleaned, report, and manifest objects
- Provider-neutral S3 adapter supports Supabase Storage, Cloudflare R2, Backblaze B2, and other S3-compatible endpoints (provider credentials required)
- PostgreSQL registry supports Supabase and Neon; SQLite remains available locally
- See [STORAGE_PROVIDERS.md](STORAGE_PROVIDERS.md) for the free-tier provider compatibility matrix and setup notes
- Private GitHub dataset repository: [datavault-datasets](https://github.com/Mark-Louie27/datavault-datasets) for manageable, version-controlled CSVs, manifests, schemas, and documentation
- Local SQLite/filesystem fallback for development only

## Data preservation
- Original raw input is stored before transformation.
- Cleaned CSV, quality report, and JSON manifest are stored as separate objects.
- SHA-256 fingerprints identify the original payload.
- Remote uploads are verified by object size and SHA-256 metadata before success is returned.
- UUID-based object keys preserve previous ingestions instead of overwriting them.
- Dataset and version metadata are registered in PostgreSQL.
- Scheduled collection fails visibly when no sources are configured or any source fails.

## Training access
Training workflows can discover datasets from either:
- the DATAVAULT API using `DataVaultClient`; or
- the private GitHub dataset repository using `GitHubDatasetClient`.

The GitHub client reads versioned manifests and verifies SHA-256 and byte size before saving artifacts locally. Pin dataset versions for reproducible experiments. See [TRAINING_DATA_ACCESS.md](TRAINING_DATA_ACCESS.md) and [GITHUB_DATASET_ACCESS.md](GITHUB_DATASET_ACCESS.md). Training code does not need direct database or object-storage credentials.

## Free-tier limits
Supabase Free currently includes 500 MB database and 1 GB file storage. Free projects can pause after one week of inactivity and do not include automatic database backups. Treat this as a development/archive starter, monitor quotas, keep 20% headroom, and maintain an independent backup. Free storage is not unlimited or a substitute for disaster recovery.

## Local setup
Windows PowerShell:
1. py -m venv .venv
2. .\.venv\Scripts\Activate.ps1
3. pip install -r requirements.txt
4. Copy-Item .env.example .env
5. uvicorn app.main:app --reload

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

## Deployment
See [DEPLOYMENT.md](DEPLOYMENT.md) for deployment setup, [STORAGE_PROVIDERS.md](STORAGE_PROVIDERS.md) for database/object-storage provider compatibility, [BACKUP_AND_RECOVERY.md](BACKUP_AND_RECOVERY.md) for independent backups and restore drills, [TRAINING_DATA_ACCESS.md](TRAINING_DATA_ACCESS.md) for API-backed ML training access, and [GITHUB_DATASET_ACCESS.md](GITHUB_DATASET_ACCESS.md) for private GitHub dataset access.

Set DATAVAULT_ALLOWED_SOURCE_HOSTS to exact approved hostnames before collection. Remote collection accepts HTTPS JSON only and rejects redirects. Collect only data you are authorized to access; respect licenses, terms, privacy obligations, and rate limits. Random row splits are not suitable for every time-series or grouped dataset.

Hosted scheduled collection requires DATAVAULT_DATABASE_URL and DATAVAULT_STORAGE_* settings. Existing DATAVAULT_R2_* settings remain supported. Local mode falls back to SQLite and local files when hosted settings are omitted.

MIT License. See LICENSE.
