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
    storage_endpoint_url: str = ""
    storage_access_key_id: str = ""
    storage_secret_access_key: str = ""
    storage_bucket: str = ""
    storage_region: str = "us-east-1"
    # Independent backup target; configure a different provider/account if possible.
    backup_storage_endpoint_url: str = ""
    backup_storage_access_key_id: str = ""
    backup_storage_secret_access_key: str = ""
    backup_storage_bucket: str = ""
    backup_storage_region: str = "us-east-1"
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
        return all(self.object_storage[k] for k in ("endpoint_url", "access_key_id", "secret_access_key", "bucket"))

    @property
    def backup_storage(self) -> dict:
        return {
            "endpoint_url": self.backup_storage_endpoint_url,
            "access_key_id": self.backup_storage_access_key_id,
            "secret_access_key": self.backup_storage_secret_access_key,
            "bucket": self.backup_storage_bucket,
            "region": self.backup_storage_region,
        }

    @property
    def backup_storage_configured(self) -> bool:
        return all(self.backup_storage[k] for k in ("endpoint_url", "access_key_id", "secret_access_key", "bucket"))

settings = Settings()
