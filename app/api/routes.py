from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
import secrets
from starlette.background import BackgroundTask
from fastapi import APIRouter, UploadFile, File, HTTPException, Header, Depends
from fastapi.responses import FileResponse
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

def require_api_key(authorization: str | None = Header(default=None)) -> None:
    if not settings.api_key:
        if settings.database_url:
            raise HTTPException(status_code=503, detail="Hosted API authentication is not configured.")
        return
    expected = f"Bearer {settings.api_key}"
    if authorization is None or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Missing or invalid API key.")

@router.get("/health")
def health():
    return {"status": "ok", "service": "DATAVAULT", "version": "0.3.0"}

@router.post("/datasets/ingest", status_code=201, dependencies=[Depends(require_api_key)])
async def ingest_dataset(file: UploadFile = File(...)):
    return await ingest_upload(file)

@router.post("/collect/http-json", status_code=201, dependencies=[Depends(require_api_key)])
async def collect_http_json(request: CollectRequest):
    content = await fetch_json_endpoint(request.url)
    return await ingest_bytes(content, "remote-source.json", request.url)

@router.get("/datasets", dependencies=[Depends(require_api_key)])
def get_datasets():
    return {"items": list_datasets(settings.database_path)}

@router.get("/datasets/{dataset_id}/versions", dependencies=[Depends(require_api_key)])
def get_dataset_versions(dataset_id: str):
    items = list_versions(settings.database_path, dataset_id)
    if not items:
        matches = [item for item in list_datasets(settings.database_path) if item["dataset_id"] == dataset_id]
        if not matches:
            raise HTTPException(status_code=404, detail="Dataset not found.")
    return {"items": items}

@router.get("/datasets/{dataset_id}/download", dependencies=[Depends(require_api_key)])
def download_dataset(dataset_id: str):
    matches = [item for item in list_datasets(settings.database_path) if item["dataset_id"] == dataset_id]
    if not matches:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    record = matches[0]
    location = record["processed_path"]
    if location.startswith("s3://"):
        temp = NamedTemporaryFile(prefix="datavault-", suffix=".csv", delete=False)
        temp_path = Path(temp.name)
        temp.close()
        try:
            materialize_file(location, temp_path)
        except Exception as exc:
            temp_path.unlink(missing_ok=True)
            raise HTTPException(status_code=502, detail="Dataset storage download failed.") from exc
        return FileResponse(
            temp_path,
            media_type="text/csv",
            filename=f"{dataset_id}.csv",
            background=BackgroundTask(temp_path.unlink, missing_ok=True),
        )

    local_path = Path(location)
    if not local_path.is_file():
        raise HTTPException(status_code=404, detail="Dataset file is missing from local storage.")
    return FileResponse(local_path, media_type="text/csv", filename=f"{dataset_id}.csv")

@router.post("/datasets/{dataset_id}/ml-export", dependencies=[Depends(require_api_key)])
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
