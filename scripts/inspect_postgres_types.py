import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import sys
from pathlib import Path
project_root = Path(r"C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense")
os.chdir(project_root)
sys.path.insert(0, str(project_root))

from backend.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    cols = db.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'fact_daily_demand'
    """)).fetchall()
    print("fact_daily_demand columns:")
    for c in cols:
        print(" ", c[0], c[1])

    # Check distinct sku_ids
    sample_skus = db.execute(text("SELECT DISTINCT sku_id FROM fact_daily_demand LIMIT 5")).fetchall()
    print("Sample sku_ids:", [s[0] for s in sample_skus])
    sample_whs = db.execute(text("SELECT DISTINCT warehouse_id FROM fact_daily_demand LIMIT 5")).fetchall()
    print("Sample wh_ids:", [s[0] for s in sample_whs])

finally:
    db.close()
