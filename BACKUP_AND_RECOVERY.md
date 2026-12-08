# DATAVAULT backup and recovery

## Design

DATAVAULT's primary PostgreSQL registry and primary S3-compatible bucket are backed up to a separately configured S3-compatible destination. Use a different provider and account where possible. The backup job:
1. Exports the dataset and version registry to JSON.
2. Enumerates every object in the primary bucket.
3. Downloads and hashes each object, then uploads it to the backup bucket under a timestamped immutable prefix.
4. Verifies remote object size and SHA-256 metadata.
5. Writes the backup manifest last. A manifest is the completion marker; incomplete runs without a manifest must not be treated as valid backups.

This is a full snapshot/copy, not incremental deduplication. It temporarily uses disk space in the GitHub Actions runner. Very large archives may exceed runner disk, runtime, or free-tier quotas; monitor dataset size.

## Required GitHub Actions secrets

In addition to primary database/storage secrets, configure:
- DATAVAULT_BACKUP_STORAGE_ENDPOINT_URL
- DATAVAULT_BACKUP_STORAGE_ACCESS_KEY_ID
- DATAVAULT_BACKUP_STORAGE_SECRET_ACCESS_KEY
- DATAVAULT_BACKUP_STORAGE_BUCKET
- DATAVAULT_BACKUP_STORAGE_REGION

Use a private backup bucket. Prefer a different provider/account from the primary bucket. Credentials must be scoped to the required buckets and stored only as GitHub Actions secrets. Do not commit secrets or paste them into chat.

## Schedule

The `DATAVAULT backup and recovery` workflow runs weekly on Sunday at 04:17 UTC and can be started manually. The collection workflow runs at 02:17 UTC. Review workflow logs and confirm a new `datavault-backups/<timestamp>/backup-manifest.json` exists after each run.

## Restore

Restore is a deliberate manual operation. It writes the snapshot's objects back to the configured primary bucket and upserts dataset/version metadata into the configured primary database. It does not delete objects or database rows that are not part of the snapshot. For a clean disaster-recovery restore, provision an empty target bucket/database first.

Run locally after setting primary and backup environment variables:

```bash
python -m app.jobs.restore_backup --manifest-key datavault-backups/YYYYMMDDTHHMMSSZ/backup-manifest.json
```

Run a restore drill against a separate test bucket and database before relying on this for production recovery. Never test restoration over the only live copy.

## Current boundaries

- Backup requires both primary and secondary S3-compatible storage credentials.
- The metadata export covers DATAVAULT's current `datasets` and `dataset_versions` tables. If future migrations add tables, update the export/restore schema.
- The workflow verifies each copied object and writes a final manifest, but this is not a substitute for a tested restore.
- The free tiers of storage providers are finite and their terms can change. A backup may consume a second full copy of the storage quota.
- No automated retention deletion is enabled; manual cleanup should only remove backups after checking that newer backups and restore tests are valid.
