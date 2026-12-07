import pandas as pd
from app.ml.export import export_train_test


def test_train_test_export_is_reproducible_and_complete(tmp_path):
    source=tmp_path/"cleaned.csv"; pd.DataFrame({"x":range(20),"y":range(20,40)}).to_csv(source,index=False)
    first=export_train_test("abc",source,tmp_path/"exports",.2,7)
    train=pd.read_csv(first["train_path"]); test=pd.read_csv(first["test_path"])
    second=export_train_test("abc",source,tmp_path/"exports",.2,7)
    assert first["train_rows"]==16 and first["test_rows"]==4
    pd.testing.assert_frame_equal(train,pd.read_csv(second["train_path"]))
    pd.testing.assert_frame_equal(test,pd.read_csv(second["test_path"]))
