import pandas as pd
from app.services.processing import process_dataset


def test_processing_removes_duplicates_and_reports_missing(tmp_path):
    raw,output,report_file=tmp_path/"input.csv",tmp_path/"clean.csv",tmp_path/"report.json"
    pd.DataFrame({"name":["Ada","Ada","Lin"],"score":[10,10,None]}).to_csv(raw,index=False)
    report=process_dataset(raw,output,report_file)
    assert report["row_count_raw"]==3 and report["row_count_processed"]==2
    assert report["duplicate_rows"]==1 and report["missing_cells"]==1
    assert output.exists() and report_file.exists() and report["imputation_performed"] is False


def test_quality_checks_find_constant_columns(tmp_path):
    raw,output,report_file=tmp_path/"input.csv",tmp_path/"clean.csv",tmp_path/"report.json"
    pd.DataFrame({"constant":[1,1,1,1],"value":[1,2,3,100]}).to_csv(raw,index=False)
    report=process_dataset(raw,output,report_file)
    assert report["constant_columns"]==["constant"] and report["numeric_outlier_counts_iqr"]["value"]>=1
