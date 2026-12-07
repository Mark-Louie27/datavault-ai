import sqlite3
from pathlib import Path

def initialize_registry(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS datasets ("
            "dataset_id TEXT PRIMARY KEY, original_filename TEXT NOT NULL, "
            "raw_path TEXT NOT NULL, processed_path TEXT NOT NULL, "
            "manifest_path TEXT NOT NULL, created_at TEXT NOT NULL, "
            "row_count INTEGER NOT NULL, column_count INTEGER NOT NULL)"
        )

def register_dataset(db_path: Path, record: dict) -> None:
    initialize_registry(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO datasets VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (record["dataset_id"], record["original_filename"], record["raw_path"],
             record["processed_path"], record["manifest_path"], record["created_at"],
             record["row_count"], record["column_count"])
        )

def list_datasets(db_path: Path) -> list[dict]:
    initialize_registry(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(
            "SELECT * FROM datasets ORDER BY created_at DESC"
        ).fetchall()]
