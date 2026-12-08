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
    r2_endpoint_url: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket: str = ""
    model_config = SettingsConfigDict(env_prefix="DATAVAULT_", env_file=".env", extra="ignore")

    @property
    def allowed_hosts(self) -> set[str]:
        return {host.strip().lower() for host in self.allowed_source_hosts.split(",") if host.strip()}

settings = Settings()
