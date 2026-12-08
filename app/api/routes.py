from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from app.core.config import settings
from app.connectors.http_json import fetch_json_endpoint
from app.services.ingestion import ingest_upload, ingest_bytes
from app.storage.registry import list_datasets, list_versions
from app.storage.object_store import materialize_file
from app.ml.export import export_train_test

router = APIRouter(prefix="/api/v1")

class CollectRequest(BaseModel):
    url: str = Field(min_length=10, max_length=2048)

class MLExportRequest(BaseModel):
    test_fraction: float = Field(default=.2, ge=.05, le=.5)
    seed: int = Field(default=42, ge=0, le=2147483647)

@router.get("/health")
def health():
    return {"status": "ok", "service": "DATAVAULT", "version": "0.3.0"}

@router.post("/datasets/ingest", status_code=201)
async def ingest_dataset(file: UploadFile = File(...)):
    return await ingest_upload(file)

@router.post("/collect/http-json", status_code=201)
async def collect_http_json(request: CollectRequest):
    content = await fetch_json_endpoint(request.url)
    return await ingest_bytes(content, "remote-source.json", request.url)

@router.get("/datasets")
def get_datasets():
    return {"items": list_datasets(settings.database_path)}

@router.get("/datasets/{dataset_id}/versions")
def get_dataset_versions(dataset_id: str):
    return {"items": list_versions(settings.database_path, dataset_id)}

@router.post("/datasets/{dataset_id}/ml-export")
def create_ml_export(dataset_id: str, request: MLExportRequest):
    matches = [item for item in list_datasets(settings.database_path) if item["dataset_id"] == dataset_id]
    if not matches:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    with TemporaryDirectory() as temp_dir:
        source = materialize_file(matches[0]["processed_path"], Path(temp_dir) / "cleaned.csv")
        try:
            return export_train_test(dataset_id, source, settings.data_dir / "exports",
                                     request.test_fraction, request.seed)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
