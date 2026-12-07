from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
import json
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.services.processing import process_dataset
from app.storage.registry import register_dataset

ALLOWED_SUFFIXES = {".csv", ".json"}

async def ingest_upload(upload: UploadFile) -> dict:
    filename = Path(upload.filename or "upload").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Supported formats: CSV and JSON.")
    content = await upload.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Upload exceeds {settings.max_upload_mb} MB.")

    dataset_id = str(uuid4())
    raw_dir = settings.data_dir / "raw"
    output_dir = settings.data_dir / "processed" / dataset_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{dataset_id}{suffix}"
    processed_path = output_dir / "cleaned.csv"
    report_path = output_dir / "quality-report.json"
    manifest_path = output_dir / "manifest.json"
    raw_path.write_bytes(content)

    try:
        report = process_dataset(raw_path, processed_path, report_path)
    except Exception as exc:
        raw_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"Could not parse dataset: {exc}") from exc

    record = {
        "dataset_id": dataset_id,
        "original_filename": filename,
        "raw_path": str(raw_path),
        "processed_path": str(processed_path),
        "manifest_path": str(manifest_path),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "row_count": report["row_count_processed"],
        "column_count": report["column_count"],
    }
    manifest_path.write_text(json.dumps({**record, "quality_report": report}, indent=2), encoding="utf-8")
    register_dataset(settings.database_path, record)
    return {"dataset": record, "quality_report": report}
