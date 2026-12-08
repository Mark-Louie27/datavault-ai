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

def export_registry(db_path: Path) -> dict:
    initialize_registry(db_path)
    if settings.database_url:
        with connect(settings.database_url, row_factory=dict_row) as conn:
            datasets = list(conn.execute("SELECT * FROM datasets ORDER BY dataset_id").fetchall())
            versions = list(conn.execute("SELECT * FROM dataset_versions ORDER BY version_id").fetchall())
    else:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            datasets = [dict(row) for row in conn.execute("SELECT * FROM datasets ORDER BY dataset_id")]
            versions = [dict(row) for row in conn.execute("SELECT * FROM dataset_versions ORDER BY version_id")]
    return {"schema_version": 1, "datasets": datasets, "dataset_versions": versions}

def restore_registry(db_path: Path, payload: dict) -> dict:
    if payload.get("schema_version") != 1:
        raise ValueError("Unsupported registry backup schema version.")
    datasets, versions = payload.get("datasets", []), payload.get("dataset_versions", [])
    if not isinstance(datasets, list) or not isinstance(versions, list):
        raise ValueError("Invalid registry backup structure.")
    initialize_registry(db_path)
    dataset_cols = ("dataset_id","original_filename","raw_path","processed_path","manifest_path","created_at","row_count","column_count")
    version_cols = ("version_id","dataset_id","content_sha256","created_at","manifest_path")
    dataset_sql = """INSERT INTO datasets VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    ON CONFLICT(dataset_id) DO UPDATE SET original_filename=excluded.original_filename,
    raw_path=excluded.raw_path, processed_path=excluded.processed_path,
    manifest_path=excluded.manifest_path, created_at=excluded.created_at,
    row_count=excluded.row_count, column_count=excluded.column_count"""
    version_sql = """INSERT INTO dataset_versions VALUES (%s,%s,%s,%s,%s)
    ON CONFLICT(version_id) DO UPDATE SET dataset_id=excluded.dataset_id,
    content_sha256=excluded.content_sha256, created_at=excluded.created_at,
    manifest_path=excluded.manifest_path"""
    if settings.database_url:
        with connect(settings.database_url) as conn:
            for row in datasets:
                conn.execute(dataset_sql, tuple(row[k] for k in dataset_cols))
            for row in versions:
                conn.execute(version_sql, tuple(row[k] for k in version_cols))
    else:
        dataset_sql = dataset_sql.replace("%s", "?")
        version_sql = version_sql.replace("%s", "?")
        with sqlite3.connect(db_path) as conn:
            for row in datasets:
                conn.execute(dataset_sql, tuple(row[k] for k in dataset_cols))
            for row in versions:
                conn.execute(version_sql, tuple(row[k] for k in version_cols))
    return {"datasets_restored": len(datasets), "versions_restored": len(versions)}
