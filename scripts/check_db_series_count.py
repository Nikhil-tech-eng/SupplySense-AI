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
from backend.routers import forecast
from sqlalchemy import text

db = SessionLocal()
try:
    total_rows = db.execute(text("SELECT count(*) FROM fact_daily_demand")).scalar()
    print("Total demand rows in DB:", total_rows)
    
    rows_per_series = db.execute(text("""
        SELECT sku_id, warehouse_id, count(*), min(date), max(date)
        FROM fact_daily_demand
        GROUP BY sku_id, warehouse_id
        ORDER BY count(*) DESC
        LIMIT 5
    """)).fetchall()
    print("Top series:")
    for r in rows_per_series:
        print(r)
finally:
    db.close()
