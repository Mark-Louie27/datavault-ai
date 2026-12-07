from pathlib import Path
import json, re
import pandas as pd


def load_dataset(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv": return pd.read_csv(path)
    if path.suffix.lower() == ".json":
        try: return pd.read_json(path)
        except ValueError: return pd.read_json(path, lines=True)
    raise ValueError("Only CSV and JSON files are supported.")


def validate_columns(frame: pd.DataFrame) -> dict:
    names=[str(c) for c in frame.columns]
    normalized=[re.sub(r"[^a-z0-9]+","_",n.strip().lower()).strip("_") for n in names]
    return {"duplicate_normalized_columns":sorted({n for n in normalized if normalized.count(n)>1}),"empty_column_names":[names[i] for i,n in enumerate(normalized) if not n]}


def process_dataset(raw_path: Path, processed_path: Path, report_path: Path) -> dict:
    frame=load_dataset(raw_path)
    if frame.empty or len(frame.columns)==0: raise ValueError("Dataset must contain at least one row and one column.")
    duplicates=int(frame.duplicated().sum()); missing={str(k):int(v) for k,v in frame.isna().sum().items()}; cleaned=frame.drop_duplicates()
    outliers={}
    for column in frame.select_dtypes(include="number").columns:
        values=frame[column].dropna()
        if len(values)>=4:
            q1,q3=values.quantile([.25,.75]); iqr=q3-q1
            outliers[str(column)]=int(((values<q1-1.5*iqr)|(values>q3+1.5*iqr)).sum())
    report={"row_count_raw":len(frame),"row_count_processed":len(cleaned),"column_count":len(frame.columns),"duplicate_rows":duplicates,"missing_values_by_column":missing,"missing_cells":int(frame.isna().sum().sum()),"columns":[str(c) for c in frame.columns],"dtypes":{str(k):str(v) for k,v in frame.dtypes.items()},"schema_checks":validate_columns(frame),"constant_columns":[str(c) for c in frame.columns if frame[c].nunique(dropna=False)<=1],"numeric_outlier_counts_iqr":outliers,"cleaning_actions":["removed_exact_duplicate_rows"],"imputation_performed":False}
    processed_path.parent.mkdir(parents=True,exist_ok=True); report_path.parent.mkdir(parents=True,exist_ok=True)
    cleaned.to_csv(processed_path,index=False); report_path.write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
