# DATAVAULT data preservation checklist

## What a successful ingestion must leave behind

| Artifact | Destination | Purpose |
|---|---|---|
| Raw source bytes | Object storage: raw/ | Original evidence; never clean in place |
| Cleaned CSV | Object storage: processed/ | Reusable analytical dataset |
| Quality report | Object storage: reports/ | Missingness, duplicates, outliers, schema findings |
| Manifest | Object storage: manifests/ | Source URL, timestamps, IDs, hashes, row/column counts |
| Dataset record | PostgreSQL | Searchable dataset registry |
| Version record | PostgreSQL | Immutable lineage and fingerprint |

## Preservation rules

1. Never overwrite raw objects; use a new dataset/version UUID key.
2. Store the original payload checksum in the registry and manifest.
3. Verify remote object size and checksum metadata after upload.
4. Do not mark an ingestion successful until all required objects and metadata are written.
5. Keep failed collection attempts visible in GitHub Actions logs; add a persistent collection-run ledger in the next schema migration.
6. Reconcile orphaned objects and incomplete database records after interrupted writes.
7. Monitor database and object-storage quotas and alert before 80% usage.
8. Export metadata and copy objects to an independent backup destination on a recurring schedule.
9. Test restoring a dataset from its manifest and object keys.
10. Apply retention only through an explicit policy; never automatically delete raw data by default.

## Supabase Free starter limits

- PostgreSQL: 500 MB per project.
- Storage: 1 GB.
- Free projects may pause after one week of inactivity.
- Free plan does not include automatic database backups.
- Supabase Storage S3 compatibility does not provide S3 object-versioning semantics; use immutable unique keys.

These are plan limits, not a guarantee of indefinite retention. Monitor actual usage and move to a larger or independent archive before quotas are exhausted.
