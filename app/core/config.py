from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    data_dir: Path = Path("data")
    max_upload_mb: int = 50
    database_path: Path = Path("data/datavault.sqlite3")
    database_url: str = ""
    api_key: str = ""
    allowed_source_hosts: str = ""
    http_timeout_seconds: float = 20.0
    # Provider-neutral S3-compatible storage (Supabase Storage, Cloudflare R2, etc.).
    storage_endpoint_url: str = ""
    storage_access_key_id: str = ""
    storage_secret_access_key: str = ""
    storage_bucket: str = ""
    storage_region: str = "us-east-1"
    # Backward-compatible Cloudflare R2 settings.
    r2_endpoint_url: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = ""
    model_config = SettingsConfigDict(env_prefix="DATAVAULT_", env_file=".env", extra="ignore")

    @property
    def allowed_hosts(self) -> set[str]:
        return {host.strip().lower() for host in self.allowed_source_hosts.split(",") if host.strip()}

    @property
    def object_storage(self) -> dict:
        return {
            "endpoint_url": self.storage_endpoint_url or self.r2_endpoint_url,
            "access_key_id": self.storage_access_key_id or self.r2_access_key_id,
            "secret_access_key": self.storage_secret_access_key or self.r2_secret_access_key,
            "bucket": self.storage_bucket or self.r2_bucket,
            "region": self.storage_region,
        }

    @property
    def object_storage_configured(self) -> bool:
        storage = self.object_storage
        return all(storage[k] for k in ("endpoint_url", "access_key_id", "secret_access_key", "bucket"))

settings = Settings()
