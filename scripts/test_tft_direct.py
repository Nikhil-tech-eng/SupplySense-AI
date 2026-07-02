import os
import torch
import pandas as pd
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
from backend.db import SessionLocal
from backend.routers.forecast import _fetch_history_frame, _choose_series

def test_inference():
    path = r".\ml_improved\tft-best.ckpt"
    model = TemporalFusionTransformer.load_from_checkpoint(path, map_location="cpu", strict=False)
    print("Model loaded successfully.")
    print("dataset_parameters keys in model:")
    if hasattr(model, "dataset_parameters"):
        print("dataset_parameters:", model.dataset_parameters.keys())
        for k in ["target", "group_ids", "static_categoricals", "static_reals", 
                  "time_varying_known_categoricals", "time_varying_known_reals", 
                  "time_varying_unknown_reals", "max_encoder_length", "max_prediction_length"]:
            print(f"  {k}: {model.dataset_parameters.get(k)}")
    
    db = SessionLocal()
    try:
        history = _fetch_history_frame(db)
        print("History fetched:", len(history))
        selected = _choose_series(history, None, None)
        print("Selected series:", len(selected))
        print("Selected columns:", selected.columns.tolist())
        print("Selected sku_id sample:", selected["sku_id"].iloc[0], "warehouse_id sample:", selected["warehouse_id"].iloc[0])
    finally:
        db.close()

if __name__ == "__main__":
    test_inference()
