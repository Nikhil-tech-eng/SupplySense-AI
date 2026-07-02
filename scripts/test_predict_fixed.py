import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import torch

project_root = Path(r"C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense")
os.chdir(project_root)
sys.path.insert(0, str(project_root))

from backend.db import SessionLocal
from backend.routers import forecast

db = SessionLocal()
try:
    tft_path = forecast._resolve_model_path("tft")
    lstm_path = forecast._resolve_model_path("lstm")
    print("Resolved TFT model path:", tft_path)
    print("Resolved LSTM model path:", lstm_path)

    for sku, wh in [("SKU001", "WH001"), (1, 1), (None, None)]:
        history = forecast._fetch_history_frame(db, sku_id=sku, warehouse_id=wh)
        selected = forecast._choose_series(history, sku, wh)
        print(f"\n--- Testing TFT with filter sku={sku}, wh={wh} (rows={len(selected)}) ---")
        res_tft = forecast._predict_tft_series(tft_path, selected)
        print("TFT Success, predictions count:", len(res_tft), "Sample:", res_tft[0])

        print(f"\n--- Testing LSTM with filter sku={sku}, wh={wh} (rows={len(selected)}) ---")
        res_lstm = forecast._predict_lstm_series(lstm_path, selected)
        print("LSTM Success, predictions count:", len(res_lstm), "Sample:", res_lstm[0])
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()

