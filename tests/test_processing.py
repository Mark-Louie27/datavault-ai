import pandas as pd
from app.services.processing import process_dataset

def test_processing_removes_duplicates_and_reports_missing(tmp_path):
    raw, output, report_file = tmp_path / "input.csv", tmp_path / "clean.csv", tmp_path / "report.json"
    pd.DataFrame({"name": ["Ada", "Ada", "Lin"], "score": [10, 10, None]}).to_csv(raw, index=False)
    report = process_dataset(raw, output, report_file)
    assert report["row_count_raw"] == 3
    assert report["row_count_processed"] == 2
    assert report["duplicate_rows"] == 1
    assert report["missing_cells"] == 1
    assert output.exists() and report_file.exists()
