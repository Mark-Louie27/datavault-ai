from fastapi import APIRouter, UploadFile, File
from app.core.config import settings
from app.services.ingestion import ingest_upload
from app.storage.registry import list_datasets

router = APIRouter(prefix="/api/v1")

@router.get("/health")
def health():
    return {"status": "ok", "service": "DATAVAULT"}

@router.post("/datasets/ingest", status_code=201)
async def ingest_dataset(file: UploadFile = File(...)):
    return await ingest_upload(file)

@router.get("/datasets")
def get_datasets():
    return {"items": list_datasets(settings.database_path)}
