from fastapi import FastAPI
from app.api.routes import router
from app.core.config import settings
from app.storage.registry import initialize_registry

app = FastAPI(
    title="DATAVAULT API",
    description="Data Acquisition & Intelligence Engine",
    version="0.3.0",
)
if settings.database_url:
    if not settings.api_key:
        raise RuntimeError("DATAVAULT_API_KEY is required when hosted Postgres is enabled.")
    if not all([settings.r2_endpoint_url, settings.r2_access_key_id, settings.r2_secret_access_key, settings.r2_bucket]):
        raise RuntimeError("All DATAVAULT_R2_* settings are required when hosted Postgres is enabled.")

initialize_registry(settings.database_path)
app.include_router(router)

@app.get("/")
def root():
    return {"name": "DATAVAULT", "version": "0.3.0", "docs": "/docs"}
