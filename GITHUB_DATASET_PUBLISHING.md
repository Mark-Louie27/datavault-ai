# DATAVAULT GitHub dataset publishing

The companion Python project now includes an atomic publisher for small and medium datasets. It creates immutable artifact paths, computes SHA-256 and byte sizes, creates a manifest, updates the catalog, and publishes all changes in one Git commit.

## Separate read and write credentials

- Training: `DATAVAULT_DATASET_GITHUB_TOKEN` — fine-grained token restricted to `datavault-datasets`, **Contents: Read-only**.
- Publishing: `DATAVAULT_DATASET_GITHUB_WRITE_TOKEN` — separate fine-grained token restricted to the same repository, **Contents: Read and write**.

Do not give the write token to training jobs, notebooks, web clients, or untrusted API requests. Store it only in a local secret manager or a protected CI secret. Never commit it or paste it into chat.

## Publish a new version

```python
from datavault.github_dataset_publisher import GitHubDatasetPublisher

with GitHubDatasetPublisher() as publisher:
    result = publisher.publish(
        dataset_id="sales-forecast",
        version="1.0.0",
        name="Sales Forecast",
        description="Monthly sales history prepared for forecasting.",
        source_description="Approved internal export",
        license_name="Internal use only",
        privacy_classification="internal",
        intended_use=["forecasting", "model evaluation"],
        artifacts={
            "raw": "data/sales_raw.csv",
            "cleaned": "data/sales_cleaned.csv",
            "processed": "data/sales_features.csv",
        },
    )

print(result["commit_sha"])
```

Allowed artifact keys are `raw`, `cleaned`, and `processed`. Each artifact must be a non-empty local file no larger than 90 MB. The publisher refuses an existing dataset version, computes hashes locally, and commits artifact files, manifest, and catalog together. A failed or concurrent branch update does not force-rewrite history; retry only after reviewing the current catalog.

Use semantic versions and never replace a published version. GitHub is not the data lake: keep large datasets in the configured S3-compatible bucket and use DATAVAULT's object-storage registry for them. GitHub should hold small/medium curated snapshots, schemas, and documentation.

The publisher targets `main` by default. For review-first publishing, instantiate it with `branch="develop-dataset-catalog"` and open a PR to `main`. Do not publish confidential or restricted records until access, retention, and data-minimization rules have been reviewed.
