from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
import hashlib
import json
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.services.processing import process_dataset
from app.storage.registry import register_dataset
from app.storage.object_store import store_file

ALLOWED_SUFFIXES = {".csv", ".json"}

async def ingest_bytes(content: bytes, filename: str, source: str = "upload") -> dict:
    safe_name = Path(filename or "dataset.json").name
    suffix = Path(safe_name).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Supported formats: CSV and JSON.")
    if not content:
        raise HTTPException(status_code=400, detail="The dataset is empty.")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Dataset exceeds {settings.max_upload_mb} MB.")

    dataset_id, version_id = str(uuid4()), str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    raw_dir = settings.data_dir / "raw"
    out_dir = settings.data_dir / "processed" / dataset_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{dataset_id}{suffix}"
    processed_path = out_dir / "cleaned.csv"
    report_path = out_dir / "quality-report.json"
    manifest_path = out_dir / "manifest.json"
    digest = hashlib.sha256(content).hexdigest()
    raw_path.write_bytes(content)

    try:
        report = process_dataset(raw_path, processed_path, report_path)
        raw_location = store_file(raw_path, f"raw/{dataset_id}{suffix}")
        processed_location = store_file(processed_path, f"processed/{dataset_id}/cleaned.csv")
        report_location = store_file(report_path, f"reports/{dataset_id}/quality-report.json")
        record = {
            "dataset_id": dataset_id, "version_id": version_id,
            "original_filename": safe_name, "source": source,
            "raw_path": raw_location, "processed_path": processed_location,
            "manifest_path": "", "quality_report_path": report_location,
            "created_at": created_at, "row_count": report["row_count_processed"],
            "column_count": report["column_count"], "content_sha256": digest,
        }
        manifest_key = f"manifests/{dataset_id}/{version_id}.json"
        manifest_path.write_text(json.dumps({**record, "quality_report": report}, indent=2), encoding="utf-8")
        record["manifest_path"] = store_file(manifest_path, manifest_key)
        manifest_path.write_text(json.dumps({**record, "quality_report": report}, indent=2), encoding="utf-8")
        store_file(manifest_path, manifest_key)
        register_dataset(settings.database_path, record)
        return {"dataset": record, "quality_report": report}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Dataset persistence failed: {type(exc).__name__}: {exc}") from exc

async def ingest_upload(upload: UploadFile) -> dict:
    return await ingest_bytes(await upload.read(), Path(upload.filename or "upload").name, "file_upload")
