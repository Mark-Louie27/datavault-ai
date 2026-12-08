import argparse
import json
from app.core.config import settings
from app.storage.restore import restore_backup

def main() -> None:
    parser = argparse.ArgumentParser(description="Restore a verified DATAVAULT backup.")
    parser.add_argument("--manifest-key", required=True, help="Manifest key in the independent backup bucket.")
    args = parser.parse_args()
    result = restore_backup(args.manifest_key, settings.database_path)
    print(json.dumps({"status": "success", **result}, indent=2))

if __name__ == "__main__":
    main()
