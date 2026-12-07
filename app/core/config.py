from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    data_dir: Path = Path("data")
    max_upload_mb: int = 50
    database_path: Path = Path("data/datavault.sqlite3")
    model_config = SettingsConfigDict(env_prefix="DATAVAULT_", env_file=".env", extra="ignore")

settings = Settings()
