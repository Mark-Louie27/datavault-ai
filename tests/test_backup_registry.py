from app.core.config import settings
from app.storage.registry import export_registry, restore_registry

def test_registry_backup_round_trip_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "database_url", "")
    db_path = tmp_path / "source.sqlite3"
    from app.storage.registry import register_dataset
    register_dataset(db_path, {
        "dataset_id": "dataset-1",
        "version_id": "version-1",
        "original_filename": "sample.csv",
        "raw_path": "s3://primary/raw/sample.csv",
        "processed_path": "s3://primary/processed/sample.csv",
        "manifest_path": "s3://primary/manifests/sample.json",
        "created_at": "2026-12-08T00:00:00+00:00",
        "row_count": 3,
        "column_count": 2,
        "content_sha256": "abc123",
    })

    snapshot = export_registry(db_path)
    restored_db = tmp_path / "restored.sqlite3"
    first = restore_registry(restored_db, snapshot)
    second = restore_registry(restored_db, snapshot)

    assert first == {"datasets_restored": 1, "versions_restored": 1}
    assert second == first
    assert export_registry(restored_db) == snapshot
