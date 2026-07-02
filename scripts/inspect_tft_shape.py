import os
import sys
from pathlib import Path

project_root = Path(r"C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense")
os.chdir(project_root)

import numpy as np
import pandas as pd

from backend.db import SessionLocal
from backend.routers.forecast import _fetch_history_frame, _choose_series
from pytorch_forecasting import TimeSeriesDataSet
from pytorch_forecasting.data import GroupNormalizer
from pytorch_forecasting import TemporalFusionTransformer


db = SessionLocal()
try:
    history = _fetch_history_frame(db, limit=365, sku_id=1, warehouse_id=1)
    selected = _choose_series(history, 1, 1)
    print('history_rows', len(history))
    print('selected_rows', len(selected))
    df = selected.copy()
    df['date'] = pd.to_datetime(df['date'])
    df['sku_id'] = df['sku_id'].astype(str)
    df['warehouse_id'] = df['warehouse_id'].astype(str)
    df['demand'] = pd.to_numeric(df['units_sold'], errors='coerce').fillna(0.0)
    for column in ['demand_value','order_count','average_order_quantity','unit_cost','selling_price','unit_margin','margin_pct','unit_weight_kg','storage_capacity_units','operating_days_per_week','promotion_discount_pct','temperature_c','precipitation_mm','competitor_price','competitor_price_index','marketing_spend','economic_index']:
        df[column] = pd.to_numeric(df[column], errors='coerce').fillna(0.0)
    for column in ['category','subcategory','abc_class','lifecycle_status','region','warehouse_type','promotion_type','holiday_name','weather_condition']:
        df[column] = df[column].fillna('Unknown').astype(str).astype('category')
    for column in ['promotion_flag','holiday_flag']:
        df[column] = df[column].fillna(False).astype(int)
    df['day_of_week'] = df['date'].dt.dayofweek.astype(int)
    df['month'] = df['date'].dt.month.astype(int)
    df['day_of_month'] = df['date'].dt.day.astype(int)
    df['week_of_year'] = df['date'].dt.isocalendar().week.astype(int)
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    start_date = df['date'].min()
    df['time_idx'] = (df['date'] - start_date).dt.days.astype(int)
    grouped = df.groupby(['sku_id','warehouse_id'], sort=False)['demand']
    df['lag_1'] = grouped.shift(1).fillna(0.0)
    df['lag_7'] = grouped.shift(7).fillna(0.0)
    df['lag_14'] = grouped.shift(14).fillna(0.0)
    df['lag_28'] = grouped.shift(28).fillna(0.0)
    df['rolling_mean_7'] = grouped.transform(lambda x: x.shift(1).rolling(window=7, min_periods=7).mean()).fillna(0.0)
    df['rolling_mean_14'] = grouped.transform(lambda x: x.shift(1).rolling(window=14, min_periods=14).mean()).fillna(0.0)
    df['rolling_mean_28'] = grouped.transform(lambda x: x.shift(1).rolling(window=28, min_periods=28).mean()).fillna(0.0)
    df['rolling_std_7'] = grouped.transform(lambda x: x.shift(1).rolling(window=7, min_periods=7).std()).fillna(0.0)
    df['rolling_std_28'] = grouped.transform(lambda x: x.shift(1).rolling(window=28, min_periods=28).std()).fillna(0.0)
    df['demand_trend'] = df['rolling_mean_7'] - df['rolling_mean_28']
    numeric_columns = ['demand','demand_value','order_count','average_order_quantity','unit_cost','selling_price','unit_margin','margin_pct','unit_weight_kg','storage_capacity_units','operating_days_per_week','promotion_discount_pct','temperature_c','precipitation_mm','competitor_price','competitor_price_index','marketing_spend','economic_index','lag_1','lag_7','lag_14','lag_28','rolling_mean_7','rolling_mean_14','rolling_mean_28','rolling_std_7','rolling_std_28','demand_trend']
    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').replace([np.inf, -np.inf], np.nan).fillna(0.0).astype(np.float32)

    static_categoricals = ['category', 'subcategory', 'abc_class', 'lifecycle_status', 'region', 'warehouse_type']
    static_reals = ['unit_cost', 'selling_price', 'unit_margin', 'margin_pct', 'unit_weight_kg', 'storage_capacity_units', 'operating_days_per_week']
    time_varying_known_categoricals = ['promotion_type', 'holiday_name']
    time_varying_known_reals = ['time_idx', 'day_of_week', 'month', 'day_of_month', 'week_of_year', 'is_weekend', 'promotion_flag', 'promotion_discount_pct', 'holiday_flag']
    time_varying_unknown_reals = ['demand','demand_value','order_count','average_order_quantity','temperature_c','precipitation_mm','competitor_price','competitor_price_index','marketing_spend','economic_index','lag_1','lag_7','lag_14','lag_28','rolling_mean_7','rolling_mean_14','rolling_mean_28','rolling_std_7','rolling_std_28','demand_trend']
    min_encoder_length = max(7, min(30, len(df) - 7))

    dataset = TimeSeriesDataSet(
        df,
        time_idx='time_idx',
        target='demand',
        group_ids=['sku_id', 'warehouse_id'],
        min_encoder_length=min_encoder_length,
        max_encoder_length=min_encoder_length,
        min_prediction_length=7,
        max_prediction_length=7,
        static_categoricals=static_categoricals,
        static_reals=static_reals,
        time_varying_known_categoricals=time_varying_known_categoricals,
        time_varying_known_reals=time_varying_known_reals,
        time_varying_unknown_reals=time_varying_unknown_reals,
        target_normalizer=GroupNormalizer(groups=['sku_id', 'warehouse_id'], transformation='softplus'),
        add_relative_time_idx=True,
        add_target_scales=True,
        add_encoder_length=True,
        allow_missing_timesteps=False,
    )
    predict_ds = TimeSeriesDataSet.from_dataset(dataset, df.copy(), predict=True, stop_randomization=True)
    dl = predict_ds.to_dataloader(train=False, batch_size=1, num_workers=0, pin_memory=False)

    model = TemporalFusionTransformer.load_from_checkpoint(str(project_root / 'ml_improved' / 'tft-best.ckpt'), strict=False, map_location='cpu')
    model.eval()
    raw = model.predict(dl, mode='quantiles', return_index=True, return_x=False, trainer_kwargs={'accelerator':'cpu','logger':False})
    print('raw_type', type(raw))
    if isinstance(raw, tuple):
        out = raw[0]
    elif hasattr(raw, 'output'):
        out = raw.output
    else:
        out = raw
    arr = out.detach().cpu().numpy() if hasattr(out, 'detach') else np.asarray(out)
    print('shape', arr.shape)
    print('ndim', arr.ndim)
    print('sample', arr[:2])
finally:
    db.close()
