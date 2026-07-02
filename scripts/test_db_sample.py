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
    history = forecast._fetch_history_frame(db)
    print("History rows:", len(history))
    if not history.empty:
        print("Sample row:")
        print(history.iloc[0].to_dict())
        selected = forecast._choose_series(history, None, None)
        print("Selected series rows:", len(selected))
        print("Selected sku_id:", selected["sku_id"].iloc[0], "warehouse_id:", selected["warehouse_id"].iloc[0])
finally:
    db.close()
