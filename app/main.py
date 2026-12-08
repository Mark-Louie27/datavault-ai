from fastapi import FastAPI
from app.api.routes import router
from app.core.config import settings
from app.storage.registry import initialize_registry

app = FastAPI(
    title="DATAVAULT API",
    description="Data Acquisition & Intelligence Engine",
    version="0.3.0",
)
if settings.database_url and not settings.api_key:
    raise RuntimeError("DATAVAULT_API_KEY is required when hosted Postgres is enabled.")

initialize_registry(settings.database_path)
app.include_router(router)

@app.get("/")
def root():
    return {"name": "DATAVAULT", "version": "0.3.0", "docs": "/docs"}
