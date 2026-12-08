import json
from app.core.config import settings
from app.storage.backup import create_backup

def main() -> None:
    if not settings.database_url and not settings.database_path.exists():
        raise RuntimeError("No local registry database found.")
    result = create_backup(settings.database_path)
    print(json.dumps({"status": "success", **result}, indent=2))

if __name__ == "__main__":
    main()
