"""
backend/routers/analytics.py
Analytics Lab — correlation matrix, distributions, outliers using pandas.
"""
import math
import os, json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
import numpy as np
import pandas as pd
from scipy import stats

from backend.db import get_db

router = APIRouter()

NUMERIC_COLS = [
    'opening_inventory', 'inbound_units', 'units_sold', 'closing_inventory',
    'inventory_turnover', 'days_of_inventory', 'stockout_units', 'inventory_value',
    'safety_stock', 'reorder_point'
]


def make_json_safe(value):
    """Recursively replace non-finite floats and NaN values with None."""
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [make_json_safe(v) for v in value]

    if value is None or isinstance(value, str) or isinstance(value, bool):
        return value

    if isinstance(value, (float, np.floating)):
        numeric = float(value)
        if math.isnan(numeric) or math.isinf(numeric):
            return None
        return numeric

    if isinstance(value, (int, np.integer)) and not isinstance(value, bool):
        return int(value)

    if isinstance(value, np.bool_):
        return bool(value)

    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            native = value.item()
            if isinstance(native, (float, int, bool)):
                return make_json_safe(native)
        except (TypeError, ValueError):
            pass

    return value


def _load_inventory_df(db: Session, cols: list[str]) -> pd.DataFrame:
    col_sql = ", ".join(cols)
    return pd.read_sql(text(f"SELECT {col_sql} FROM fact_daily_inventory LIMIT 5000"), db.bind).dropna()
    return df.dropna()


@router.get("/correlation-matrix")
def correlation_matrix(db: Session = Depends(get_db)):
    """Pearson correlation between numeric inventory columns."""
    df = _load_inventory_df(db, NUMERIC_COLS)

    corr = df.corr(method="pearson", numeric_only=True).round(4)
    corr = corr.replace([np.inf, -np.inf], np.nan)

    cols = list(corr.columns)
    matrix = []
    for i, row_name in enumerate(cols):
        for j, col_name in enumerate(cols):
            value = corr.loc[row_name, col_name]
            if pd.isna(value) or not np.isfinite(value):
                value = None
            elif isinstance(value, (np.floating, np.integer)):
                value = float(value)
            elif isinstance(value, float):
                value = float(value)
            matrix.append([i, j, value])

    response_data = {"columns": cols, "matrix": matrix, "row_count": len(df)}
    response_data = make_json_safe(response_data)
    return response_data


@router.get("/distribution/{column_name}")
def distribution(column_name: str, db: Session = Depends(get_db)):
    """Histogram of a numeric column using 20 bins via pandas."""
    allowed = set(NUMERIC_COLS)
    if column_name not in allowed:
        raise HTTPException(400, f"Column must be one of: {', '.join(sorted(allowed))}")

    series = _load_inventory_df(db, [column_name])[column_name].dropna()
    bins = pd.cut(series, bins=20, precision=2).value_counts().sort_index()
    return {"column": column_name, "total_records": len(series),
            "mean": round(float(series.mean()), 2), "median": round(float(series.median()), 2),
            "std": round(float(series.std()), 2), "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
            "bins": [{"bin_start": round(float(interval.left), 2),
                      "bin_end": round(float(interval.right), 2),
                      "label": f"{interval.left:.1f}-{interval.right:.1f}",
                      "frequency": int(count)} for interval, count in bins.items()]}
    series = df[column_name].dropna()

    bins = pd.cut(series, bins=20, precision=2)
    counts = bins.value_counts().sort_index()

    result = []
    for interval, count in counts.items():
        result.append({
            "bin_start": round(float(interval.left), 2),
            "bin_end":   round(float(interval.right), 2),
            "label":     f"{interval.left:.1f}–{interval.right:.1f}",
            "frequency": int(count)
        })

    return {
        "column": column_name,
        "total_records": len(series),
        "mean":   round(float(series.mean()), 2),
        "median": round(float(series.median()), 2),
        "std":    round(float(series.std()), 2),
        "min":    round(float(series.min()), 2),
        "max":    round(float(series.max()), 2),
        "bins":   result
    }


@router.get("/outliers")
def outliers(db: Session = Depends(get_db)):
    """Z-score outlier detection on units_sold (abs(z) > 3)."""
    df = pd.read_sql(text("""
        SELECT date, sku_id, warehouse_id, units_sold, closing_inventory,
               stock_status, inventory_value
        FROM fact_daily_inventory
        WHERE units_sold IS NOT NULL LIMIT 10000
    """), db.bind).dropna(subset=["units_sold"])
    df = df.dropna(subset=['units_sold'])
    df['z_score'] = stats.zscore(df['units_sold'].astype(float))
    outliers_df = df[df['z_score'].abs() > 3].sort_values('z_score', ascending=False).head(20)
    outliers_df['z_score'] = outliers_df['z_score'].round(3)

    return {
        "total_records": len(df),
        "outlier_count": len(outliers_df),
        "threshold": 3.0,
        "outliers": outliers_df.to_dict(orient='records')
    }


@router.get("/summary-stats")
def summary_stats(db: Session = Depends(get_db)):
    """Summary statistics for all numeric columns."""
    df = _load_inventory_df(db, NUMERIC_COLS)
    desc = df.describe().round(2)
    return {
        "columns": NUMERIC_COLS,
        "stats": desc.to_dict(),
        "row_count": len(df)
    }
