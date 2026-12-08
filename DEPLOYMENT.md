# DATAVAULT deployment and durable storage

## Recommended zero-cost starting stack

- Render: FastAPI API host (free web service; sleeps when idle and has an ephemeral filesystem).
- GitHub Actions: weekly collection every Sunday at 02:17 UTC (11:17 Japan / 10:17 Philippines), plus manual dispatch.
- Supabase Free: PostgreSQL metadata registry (500 MB database quota).
- Supabase Storage Free: original and processed dataset objects (1 GB file-storage quota).
- Local SQLite/filesystem: development only; never treat as hosted durable storage.

Supabase is used for both the database and object storage to avoid requiring a separate Cloudflare R2 billing activation. Supabase Storage exposes an S3-compatible API, so DATAVAULT's boto3 adapter can use it. Free projects can pause after one week of inactivity; monitor project status and usage.

Free tier is a starting allowance, not unlimited archival storage. Supabase Free does not include automatic database backups. Keep independent exports of important metadata and objects.

## 1. Supabase project and PostgreSQL

1. Create a Supabase project on the Free plan.
2. Open Project Settings → Database → Connection string.
3. Copy the Session Pooler URI for hosted services where direct IPv6 connectivity may be an issue. Ensure SSL is enabled (sslmode=require).
4. Set the URI as DATAVAULT_DATABASE_URL in Render and GitHub Actions secrets.
5. Keep the database password private. DATAVAULT initializes its metadata tables automatically.

## 2. Supabase Storage (S3-compatible)

1. In Supabase Dashboard, open Storage and create a private bucket named datavault-archive.
2. Open Storage → Configuration → S3, enable the S3 protocol if needed, and generate an S3 access key and secret key.
3. Copy the S3 endpoint and region shown by the dashboard. Use the direct storage hostname supplied there; do not construct it manually.
4. Configure:
   - DATAVAULT_STORAGE_ENDPOINT_URL = dashboard S3 endpoint
   - DATAVAULT_STORAGE_ACCESS_KEY_ID = generated S3 access key
   - DATAVAULT_STORAGE_SECRET_ACCESS_KEY = generated S3 secret key
   - DATAVAULT_STORAGE_BUCKET = datavault-archive
   - DATAVAULT_STORAGE_REGION = dashboard-provided region
5. These S3 credentials are server-side secrets with broad storage access and bypass Storage RLS. Store them only in Render/GitHub secrets, never in frontend code or Git.

The storage adapter verifies each upload by checking the remote object's size and SHA-256 metadata before returning success. Each dataset gets a UUID-based object key so normal ingestion does not overwrite earlier files. Supabase S3 compatibility does not provide S3 object-versioning semantics; DATAVAULT therefore uses immutable, unique keys and records version lineage in PostgreSQL.

## 3. Render API

1. Connect Mark-Louie27/datavault-ai to Render as a Blueprint.
2. Confirm the service deploys from main, not an implementation branch.
3. Set DATAVAULT_DATABASE_URL, all DATAVAULT_STORAGE_* values, DATAVAULT_ALLOWED_SOURCE_HOSTS, and a strong random DATAVAULT_API_KEY.
4. Deploy and test /api/v1/health and /docs.
5. Keep local disk for temporary processing only. The durable copy must be confirmed in Supabase Storage and its metadata registered in Postgres.

The API supports legacy DATAVAULT_R2_* settings for existing Cloudflare R2 deployments. Prefer DATAVAULT_STORAGE_* for new deployments.

## 4. GitHub Actions secrets

In GitHub Settings → Secrets and variables → Actions, add:

- DATAVAULT_DATABASE_URL
- DATAVAULT_STORAGE_ENDPOINT_URL
- DATAVAULT_STORAGE_ACCESS_KEY_ID
- DATAVAULT_STORAGE_SECRET_ACCESS_KEY
- DATAVAULT_STORAGE_BUCKET
- DATAVAULT_STORAGE_REGION
- DATAVAULT_ALLOWED_SOURCE_HOSTS
- DATAVAULT_SOURCES_JSON

The source configuration is a JSON array of approved HTTPS JSON endpoints, for example:

    [{"name":"sample-public-api","url":"https://api.example.org/data.json"}]

The exact hostname must also be included in DATAVAULT_ALLOWED_SOURCE_HOSTS. Replace the example with a source you are authorized to collect from. Respect its license, terms, privacy obligations, and rate limits.

The weekly workflow now fails if no sources are configured, if any source fails, or if durable database/object storage is missing. Review Actions logs after manual runs. GitHub may delay scheduled jobs under load; schedule events run only from the default branch.

## 5. Data preservation behavior

For each successful ingestion, DATAVAULT preserves:
- Original raw input (before cleaning).
- Cleaned CSV output.
- Quality report.
- JSON manifest with source, dataset/version IDs, row/column counts, timestamp, and SHA-256 fingerprint.
- PostgreSQL dataset and version registry records.

Object upload is not considered successful until remote size and SHA-256 metadata are checked. A failed source makes the collection workflow fail visibly instead of silently passing.

Important limitation: database and object storage are separate systems, so a process crash can leave an orphan object or an incomplete registry write. The next hardening step is a reconciliation job that compares manifests, database rows, and object inventory. Keep unique object keys and do not delete old objects as part of ordinary ingestion.

## 6. Backup and quota policy

- Monitor Supabase database and Storage usage; Free quotas are 500 MB database and 1 GB object storage.
- Keep at least 20% free headroom; stop or alert before 80% usage.
- Export PostgreSQL metadata regularly to a separate location.
- Periodically download raw files, cleaned files, reports, and manifests to an independent backup destination.
- Test restore procedures, not just backup creation.
- Never rely on the same Supabase project as the only copy of valuable data.
- Free plan has no automatic backups; plan an independent backup before treating the archive as production-critical.

## 7. Local development

Omit hosted database and storage settings to use local SQLite/filesystem fallback.

Windows PowerShell:
- py -m venv .venv
- .\.venv\Scripts\Activate.ps1
- pip install -r requirements.txt
- Copy-Item .env.example .env
- uvicorn app.main:app --reload

Use only public/authorized APIs. Do not bypass authentication, paywalls, rate limits, or access controls.


## 8. Alternative free-tier providers

DATAVAULT's registry accepts PostgreSQL connection URIs, so Neon PostgreSQL can be used instead of Supabase PostgreSQL. DATAVAULT's existing object-store adapter uses the S3 API, so other S3-compatible providers can be configured without changing the ingestion pipeline. See [STORAGE_PROVIDERS.md](STORAGE_PROVIDERS.md) for the provider matrix, environment variables, and limitations.

Examples of supported combinations:
- Supabase PostgreSQL + Supabase Storage.
- Neon PostgreSQL + Cloudflare R2.
- Neon PostgreSQL + Backblaze B2.
- Supabase or Neon PostgreSQL + Tigris/Filebase after validating the provider's S3 endpoint and upload behavior.

Only one primary database and one primary object-storage endpoint are active at a time. Multi-cloud replication and automatic secondary backups are not implemented yet. A second account or bucket is not a backup until an automated copy/export and a successful restore test are in place.

The current database adapter is PostgreSQL + SQLite only. MongoDB Atlas, Turso/libSQL, Cloudflare D1, Firebase, and Redis are not drop-in database replacements; they need separate adapters and schema migrations.


## 9. Independent backup and recovery

See [BACKUP_AND_RECOVERY.md](BACKUP_AND_RECOVERY.md) for the scheduled backup workflow, required secondary-storage secrets, checksum verification, and manual restore command.

Add these additional GitHub Actions secrets for the backup workflow:
- DATAVAULT_BACKUP_STORAGE_ENDPOINT_URL
- DATAVAULT_BACKUP_STORAGE_ACCESS_KEY_ID
- DATAVAULT_BACKUP_STORAGE_SECRET_ACCESS_KEY
- DATAVAULT_BACKUP_STORAGE_BUCKET
- DATAVAULT_BACKUP_STORAGE_REGION

Use a private destination bucket in a different provider/account when possible. The backup workflow runs Sunday 04:17 UTC after the 02:17 UTC collection workflow. A successful run prints a timestamped manifest key. Restore manually with `python -m app.jobs.restore_backup --manifest-key <manifest-key>` after configuring both primary and backup credentials. Test against an empty recovery target before relying on a disaster-recovery procedure.
