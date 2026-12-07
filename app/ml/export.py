from pathlib import Path
import json
import pandas as pd


def export_train_test(dataset_id: str,processed_path: Path,output_dir: Path,test_fraction: float=.2,seed: int=42) -> dict:
    if not .05<=test_fraction<=.5: raise ValueError("test_fraction must be between 0.05 and 0.5.")
    frame=pd.read_csv(processed_path)
    if len(frame)<2: raise ValueError("At least two rows are required for a train/test split.")
    shuffled=frame.sample(frac=1,random_state=seed).reset_index(drop=True); split=max(1,min(len(shuffled)-1,int(len(shuffled)*(1-test_fraction))))
    train,test=shuffled.iloc[:split],shuffled.iloc[split:]; dest=output_dir/dataset_id; dest.mkdir(parents=True,exist_ok=True)
    train_path,test_path=dest/"train.csv",dest/"test.csv"; train.to_csv(train_path,index=False); test.to_csv(test_path,index=False)
    meta={"dataset_id":dataset_id,"format":"csv","train_rows":len(train),"test_rows":len(test),"test_fraction_requested":test_fraction,"random_seed":seed,"columns":list(frame.columns),"note":"Random row split only. Use time-based or group-based splitting for temporal or grouped data.","train_path":str(train_path),"test_path":str(test_path)}
    (dest/"export-manifest.json").write_text(json.dumps(meta,indent=2),encoding="utf-8"); return meta
