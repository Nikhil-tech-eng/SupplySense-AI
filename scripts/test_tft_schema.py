import os, sys, traceback
from pathlib import Path
import pandas as pd
import numpy as np
import torch
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

os.chdir(r"C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense")
sys.path.insert(0, r"C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense")

from backend.routers import forecast

# Let's inspect model.dataset_parameters
path = forecast._resolve_model_path("tft")
print("Model path:", path)
model = TemporalFusionTransformer.load_from_checkpoint(path, map_location="cpu", strict=False)
print("Model dataset_parameters:")
for k, v in model.dataset_parameters.items():
    print(f"  {k}: {repr(v)[:100]}")

# Build synthetic data or real data
from backend.db import SessionLocal
db = SessionLocal()
history = forecast._fetch_history_frame(db)
selected = forecast._choose_series(history, None, None)
print("Selected len:", len(selected))
print("Selected cols:", selected.columns.tolist())

# Format dataframe to match what dataset_parameters needs
for name, enc in model.dataset_parameters.get("categorical_encoders", {}).items():
    print(f"Encoder: {name} (type: {type(enc).__name__}, add_nan={getattr(enc, 'add_nan', None)})")
    classes = getattr(enc, "classes_", None)
    if isinstance(classes, dict):
        sample_keys = list(classes.keys())[:5]
        print(f"   dict keys sample ({len(classes)} total): {sample_keys}, types: {[type(k) for k in sample_keys]}")
    else:
        print(f"   classes_: {classes}")

# Also let's check static_categoricals, time_varying_known_categoricals etc.
print("static_categoricals:", model.dataset_parameters.get("static_categoricals"))
print("time_varying_known_categoricals:", model.dataset_parameters.get("time_varying_known_categoricals"))

try:
    preds = forecast._predict_tft_series(path, selected)
    print("Inference success! Output:", preds)
except Exception as e:
    traceback.print_exc()

