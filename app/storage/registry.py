import sqlite3
from pathlib import Path
from psycopg import connect
from psycopg.rows import dict_row
from app.core.config import settings

_DATASETS_SQL = """CREATE TABLE IF NOT EXISTS datasets (
 dataset_id TEXT PRIMARY KEY, original_filename TEXT NOT NULL, raw_path TEXT NOT NULL,
 processed_path TEXT NOT NULL, manifest_path TEXT NOT NULL, created_at TEXT NOT NULL,
 row_count BIGINT NOT NULL, column_count BIGINT NOT NULL)"""
_VERSIONS_SQL = """CREATE TABLE IF NOT EXISTS dataset_versions (
 version_id TEXT PRIMARY KEY, dataset_id TEXT NOT NULL REFERENCES datasets(dataset_id),
 content_sha256 TEXT NOT NULL, created_at TEXT NOT NULL, manifest_path TEXT NOT NULL)"""

def initialize_registry(db_path: Path) -> None:
    if settings.database_url:
        with connect(settings.database_url) as conn:
            conn.execute(_DATASETS_SQL)
            conn.execute(_VERSIONS_SQL)
        return
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(_DATASETS_SQL)
        conn.execute(_VERSIONS_SQL)

def register_dataset(db_path: Path, record: dict) -> None:
    initialize_registry(db_path)
    values = (record["dataset_id"], record["original_filename"], record["raw_path"],
        record["processed_path"], record["manifest_path"], record["created_at"],
        record["row_count"], record["column_count"])
    version = (record["version_id"], record["dataset_id"], record["content_sha256"],
        record["created_at"], record["manifest_path"])
    if settings.database_url:
        with connect(settings.database_url) as conn:
            conn.execute("INSERT INTO datasets VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", values)
            conn.execute("INSERT INTO dataset_versions VALUES (%s,%s,%s,%s,%s)", version)
        return
    with sqlite3.connect(db_path) as conn:
        conn.execute("INSERT INTO datasets VALUES (?,?,?,?,?,?,?,?)", values)
        conn.execute("INSERT INTO dataset_versions VALUES (?,?,?,?,?)", version)

def list_datasets(db_path: Path) -> list[dict]:
    initialize_registry(db_path)
    if settings.database_url:
        with connect(settings.database_url, row_factory=dict_row) as conn:
            return list(conn.execute("SELECT * FROM datasets ORDER BY created_at DESC").fetchall())
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute("SELECT * FROM datasets ORDER BY created_at DESC").fetchall()]

def list_versions(db_path: Path, dataset_id: str) -> list[dict]:
    initialize_registry(db_path)
    if settings.database_url:
        with connect(settings.database_url, row_factory=dict_row) as conn:
            return list(conn.execute("SELECT * FROM dataset_versions WHERE dataset_id=%s ORDER BY created_at DESC", (dataset_id,)).fetchall())
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute("SELECT * FROM dataset_versions WHERE dataset_id=? ORDER BY created_at DESC", (dataset_id,)).fetchall()]
