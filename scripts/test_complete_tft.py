import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""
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
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

model_path = forecast._resolve_model_path("tft")
print("Model path:", model_path)
model = TemporalFusionTransformer.load_from_checkpoint(model_path, map_location="cpu", strict=False)
model.eval()

# Let's inspect dataset_parameters
dp = model.dataset_parameters
print("DP static_categoricals:", dp.get("static_categoricals"))
print("DP time_varying_known_categoricals:", dp.get("time_varying_known_categoricals"))
print("DP time_varying_known_reals:", dp.get("time_varying_known_reals"))
print("DP time_varying_unknown_reals:", dp.get("time_varying_unknown_reals"))
print("DP min_encoder_length:", dp.get("min_encoder_length"))
print("DP max_encoder_length:", dp.get("max_encoder_length"))
print("DP min_prediction_length:", dp.get("min_prediction_length"))
print("DP max_prediction_length:", dp.get("max_prediction_length"))
print("DP target:", dp.get("target"))
print("DP group_ids:", dp.get("group_ids"))

db = SessionLocal()
try:
    # Fetch full history for SKU001 and WH001
    rows = db.execute(forecast.text("""
        SELECT
            d.date,
            d.sku_id,
            d.warehouse_id,
            d.units_sold,
            d.demand_value,
            d.order_count,
            d.average_order_quantity,
            p.category,
            p.subcategory,
            p.selling_price,
            p.unit_cost,
            p.unit_margin,
            p.margin_pct,
            p.unit_weight_kg,
            p.abc_class,
            p.lifecycle_status,
            w.region,
            w.warehouse_type,
            w.storage_capacity_units,
            w.operating_days_per_week,
            f.promotion_flag,
            f.promotion_type,
            f.promotion_discount_pct,
            f.holiday_flag,
            f.holiday_name,
            f.temperature_c,
            f.precipitation_mm,
            f.weather_condition,
            f.competitor_price,
            f.competitor_price_index,
            f.marketing_spend,
            f.economic_index
        FROM fact_daily_demand d
        JOIN dim_products p ON p.sku_id = d.sku_id
        JOIN dim_warehouses w ON w.warehouse_id = d.warehouse_id
        LEFT JOIN fact_daily_features f
            ON f.date = d.date
           AND f.sku_id = d.sku_id
           AND f.warehouse_id = d.warehouse_id
        WHERE d.sku_id = 'SKU001' AND d.warehouse_id = 'WH001'
        ORDER BY d.date ASC
    """)).mappings().all()
    
    df = pd.DataFrame(rows)
    print(f"Fetched {len(df)} rows for SKU001-WH001")
    
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    df["sku_id"] = df["sku_id"].astype(str)
    df["warehouse_id"] = df["warehouse_id"].astype(str)
    df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce").fillna(0.0).astype(np.float32)
    
    # Feature engineering matching training
    for col in [
        "demand_value", "order_count", "average_order_quantity", "unit_cost", "selling_price",
        "unit_margin", "margin_pct", "unit_weight_kg", "storage_capacity_units", "operating_days_per_week",
        "promotion_discount_pct", "temperature_c", "precipitation_mm", "competitor_price",
        "competitor_price_index", "marketing_spend", "economic_index"
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(np.float32)

    df["day_of_week"] = df["date"].dt.dayofweek.astype(str)
    df["month"] = df["date"].dt.month.astype(str)
    df["is_weekend"] = (df["date"].dt.dayofweek >= 5).astype(str)
    
    df["category"] = df["category"].fillna("Electronics").astype(str)
    df["subcategory"] = df["subcategory"].fillna("Accessories").astype(str)
    df["abc_class"] = df["abc_class"].fillna("A").astype(str)
    df["lifecycle_status"] = df["lifecycle_status"].fillna("Active").astype(str)
    df["promotion_type"] = df["promotion_type"].fillna("None").astype(str)
    df["holiday_name"] = df["holiday_name"].fillna("None").astype(str)

    df["promotion_flag"] = pd.to_numeric(df["promotion_flag"], errors="coerce").fillna(0.0).astype(np.float32)
    df["holiday_flag"] = pd.to_numeric(df["holiday_flag"], errors="coerce").fillna(0.0).astype(np.float32)

    start_date = df["date"].min()
    df["time_idx"] = (df["date"] - start_date).dt.days.astype(int)

    grouped = df.groupby(["sku_id", "warehouse_id"], sort=False)["units_sold"]
    df["lag_1"] = grouped.shift(1).fillna(0.0).astype(np.float32)
    df["lag_7"] = grouped.shift(7).fillna(0.0).astype(np.float32)
    df["lag_14"] = grouped.shift(14).fillna(0.0).astype(np.float32)
    df["lag_28"] = grouped.shift(28).fillna(0.0).astype(np.float32)
    df["rolling_mean_7"] = grouped.transform(lambda x: x.shift(1).rolling(7, min_periods=1).mean()).fillna(0.0).astype(np.float32)
    df["rolling_mean_14"] = grouped.transform(lambda x: x.shift(1).rolling(14, min_periods=1).mean()).fillna(0.0).astype(np.float32)
    df["rolling_mean_28"] = grouped.transform(lambda x: x.shift(1).rolling(28, min_periods=1).mean()).fillna(0.0).astype(np.float32)

    # Use TimeSeriesDataSet.from_parameters
    predict_ds = TimeSeriesDataSet.from_parameters(
        model.dataset_parameters,
        df,
        predict=True,
        stop_randomization=True
    )
    print("predict_ds successfully created!")
    dl = predict_ds.to_dataloader(train=False, batch_size=1, num_workers=0, pin_memory=False)
    raw_pred = model.predict(dl, mode="quantiles", return_index=True, return_x=False, trainer_kwargs={"accelerator": "cpu", "logger": False})
    print("model.predict success!")
    if isinstance(raw_pred, tuple):
        arr = raw_pred[0].detach().cpu().numpy()
    else:
        arr = raw_pred.detach().cpu().numpy()
    print("Array shape:", arr.shape)
    print("Sample values (horizon=7):", arr[0, :7, :])
finally:
    db.close()
