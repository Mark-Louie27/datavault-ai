from pathlib import Path
import json
import pandas as pd

def load_dataset(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() == ".json":
        try:
            return pd.read_json(path)
        except ValueError:
            return pd.read_json(path, lines=True)
    raise ValueError("Only CSV and JSON files are supported.")

def process_dataset(raw_path: Path, processed_path: Path, report_path: Path) -> dict:
    frame = load_dataset(raw_path)
    duplicate_rows = int(frame.duplicated().sum())
    missing = {str(k): int(v) for k, v in frame.isna().sum().items()}
    cleaned = frame.drop_duplicates()  # Conservative: report missing values; do not impute.
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(processed_path, index=False)
    report = {
        "row_count_raw": int(len(frame)),
        "row_count_processed": int(len(cleaned)),
        "column_count": int(len(frame.columns)),
        "duplicate_rows": duplicate_rows,
        "missing_values_by_column": missing,
        "missing_cells": int(frame.isna().sum().sum()),
        "columns": [str(c) for c in frame.columns],
        "dtypes": {str(k): str(v) for k, v in frame.dtypes.items()},
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
