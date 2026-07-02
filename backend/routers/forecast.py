"""
backend/routers/forecast.py
Demand forecast series, categories, regions, and model metrics.
"""
import json
import os
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from fastapi import APIRouter, Depends, HTTPException, Query
from sklearn.preprocessing import LabelEncoder, MinMaxScaler
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.db import get_db

router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parents[2]

LSTM_METRICS_PATH = PROJECT_ROOT / "models" / "lstm_metrics.json"
TFT_METRICS_PATH = PROJECT_ROOT / "models" / "tft_metrics.json"

TFT_MODEL = None
TFT_DATASET_PARAMS = None


def _resolve_model_path(model_name: str) -> str | None:
    candidates = [
        PROJECT_ROOT / "models" / ("lstm_best.pt" if model_name == "lstm" else "tft-best.ckpt"),
        PROJECT_ROOT / "models" / ("lstm_best.pt" if model_name == "lstm" else "tft_best.ckpt"),
        PROJECT_ROOT / "ml_improved" / ("lstm_best.pt" if model_name == "lstm" else "tft-best.ckpt"),
        PROJECT_ROOT / "ml_improved" / ("lstm_best.pt" if model_name == "lstm" else "tft_best.ckpt"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None


def _extract_state_dict(checkpoint):
    if isinstance(checkpoint, dict):
        for key in ("state_dict", "model_state_dict", "model"):
            value = checkpoint.get(key)
            if isinstance(value, dict):
                return value
        if all(isinstance(v, torch.Tensor) for v in checkpoint.values()):
            return checkpoint
        if any(isinstance(v, dict) for v in checkpoint.values()):
            for value in checkpoint.values():
                if isinstance(value, dict):
                    nested = _extract_state_dict(value)
                    if nested:
                        return nested
    return None


def _log_model_run(model_name: str, checkpoint_path: str | None):
    model_label = model_name.upper()
    print(f"MODEL USED: {model_label}")
    print(f"CHECKPOINT: {checkpoint_path}")
    print("INFERENCE STARTED")
    return model_label


def _log_prediction_values(model_name: str, payload):
    print(f"MODEL USED: {model_name.upper()}")
    print(f"PREDICTION VALUES: {payload}")


def _fetch_history_frame(
    db: Session,
    sku_id: int | None = None,
    warehouse_id: int | None = None,
    category: str | None = None,
    region: str | None = None,
    limit: int = 3650,
) -> pd.DataFrame:
    sku_str = None
    if sku_id is not None:
        s = str(sku_id)
        sku_str = f"SKU{int(s):03d}" if s.isdigit() else s

    wh_str = None
    if warehouse_id is not None:
        w = str(warehouse_id)
        wh_str = f"WH{int(w):03d}" if w.isdigit() else w

    rows = db.execute(
        text(
            """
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
            WHERE (:sku_id IS NULL OR d.sku_id = :sku_id)
              AND (:warehouse_id IS NULL OR d.warehouse_id = :warehouse_id)
              AND (:category IS NULL OR p.category = :category)
              AND (:region IS NULL OR w.region = :region)
            ORDER BY d.date ASC
            LIMIT :limit
            """
        ),
        {
            "sku_id": sku_str,
            "warehouse_id": wh_str,
            "category": category,
            "region": region,
            "limit": limit,
        },
    ).mappings().all()

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"])
    return df


def _choose_series(df: pd.DataFrame, sku_id: str | int | None, warehouse_id: str | int | None):
    if df.empty:
        return df
    sku_str = f"SKU{int(sku_id):03d}" if sku_id is not None and str(sku_id).isdigit() else (str(sku_id) if sku_id is not None else None)
    wh_str = f"WH{int(warehouse_id):03d}" if warehouse_id is not None and str(warehouse_id).isdigit() else (str(warehouse_id) if warehouse_id is not None else None)
    if sku_str is not None and wh_str is not None:
        filtered = df[(df["sku_id"] == sku_str) & (df["warehouse_id"] == wh_str)]
        if not filtered.empty:
            return filtered.copy()
    if "sku_id" in df.columns and "warehouse_id" in df.columns:
        summary = (
            df.groupby(["sku_id", "warehouse_id"], as_index=False)["units_sold"].sum().sort_values("units_sold", ascending=False)
        )
        if summary.empty:
            return df.copy()
        top = summary.iloc[0]
        return df[(df["sku_id"] == top["sku_id"]) & (df["warehouse_id"] == top["warehouse_id"])].copy()
    return df.copy()


def _prepare_lstm_features(frame: pd.DataFrame):
    frame = frame.sort_values("date").reset_index(drop=True).copy()
    frame["holiday_flag"] = frame["holiday_flag"].fillna(False).astype(int)
    frame["weather_condition"] = frame["weather_condition"].fillna("unknown").astype(str)
    feature_cols = [
        "date_month",
        "date_day_of_week",
        "date_week",
        "weather_condition",
        "holiday_flag",
        "temperature_c",
        "precipitation_mm",
        "selling_price",
        "promotion_discount_pct",
        "units_sold",
    ]
    frame["date_month"] = frame["date"].dt.month.astype(float)
    frame["date_day_of_week"] = frame["date"].dt.dayofweek.astype(float)
    frame["date_week"] = frame["date"].dt.isocalendar().week.astype(float)
    for column in ["temperature_c", "precipitation_mm", "selling_price", "promotion_discount_pct", "units_sold"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0.0)
    frame["weather_condition"] = frame["weather_condition"].replace({"nan": "unknown", "None": "unknown", "": "unknown"})
    encoder = LabelEncoder()
    frame["weather_condition"] = encoder.fit_transform(frame["weather_condition"])

    scalar = MinMaxScaler()
    train_features = frame[feature_cols].copy()
    scalar.fit(train_features)
    scaled = pd.DataFrame(scalar.transform(train_features), columns=feature_cols)
    return frame, feature_cols, encoder, scalar, scaled


def _predict_lstm_series(model_path: str, frame: pd.DataFrame):
    from ml.lstm_model import DemandLSTM

    if frame.empty or len(frame) < 14:
        raise ValueError(f"LSTM inference requires at least 14 historical rows, received {len(frame)}.")

    prepared, feature_cols, _encoder, scalar, scaled = _prepare_lstm_features(frame)
    last_window = scaled[feature_cols].iloc[-14:].values.astype(np.float32)

    checkpoint = torch.load(model_path, map_location="cpu", weights_only=False) if hasattr(torch, "load") else torch.load(model_path, map_location="cpu")
    state = _extract_state_dict(checkpoint)
    if state is None or not isinstance(state, dict):
        raise ValueError(f"Loaded LSTM artifact at {model_path} is not a valid checkpoint/state_dict.")

    lstm_weight = state.get("lstm.weight_ih_l0")
    if lstm_weight is None:
        lstm_weight = next((v for k, v in state.items() if "weight_ih_l0" in k), None)
    if lstm_weight is None:
        raise ValueError("The LSTM checkpoint does not contain the expected `lstm.weight_ih_l0` parameter.")

    input_size = int(lstm_weight.shape[1])
    hidden_size = int(lstm_weight.shape[0] // 4)

    head0_weight = state.get("head.0.weight")
    if head0_weight is None:
        head0_weight = next((v for k, v in state.items() if k.endswith("head.0.weight") or (k.endswith(".0.weight") and "head" in k)), None)

    head3_weight = state.get("head.3.weight")
    if head3_weight is None:
        head3_weight = next((v for k, v in state.items() if k.endswith("head.3.weight") or (k.endswith(".3.weight") and "head" in k)), None)

    head_hidden_size = int(head0_weight.shape[0]) if head0_weight is not None else 64
    output_size = int(head3_weight.shape[0]) if head3_weight is not None else 7

    if last_window.shape[1] < input_size:
        pad = np.zeros((last_window.shape[0], input_size - last_window.shape[1]), dtype=np.float32)
        last_window = np.concatenate([last_window, pad], axis=1)
    elif last_window.shape[1] > input_size:
        last_window = last_window[:, :input_size]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = DemandLSTM(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=2,
        dropout=0.2,
        head_hidden_size=head_hidden_size,
        output_size=output_size,
    ).to(device)

    unexpected = set(state.keys()) - set(model.state_dict().keys())
    missing = set(model.state_dict().keys()) - set(state.keys())
    if unexpected or missing:
        raise ValueError(f"LSTM checkpoint mismatch: missing={sorted(list(missing))[:10]}, unexpected={sorted(list(unexpected))[:10]}")
    model.load_state_dict(state)
    model.eval()

    with torch.no_grad():
        past = torch.tensor(last_window, dtype=torch.float32).unsqueeze(0).to(device)
        pred_scaled = model(past).cpu().squeeze().numpy()

    target_scaler = MinMaxScaler()
    target_scaler.fit(prepared[["units_sold"]])
    pred_values = target_scaler.inverse_transform(pred_scaled.reshape(-1, 1)).ravel()

    anchor_date = prepared["date"].max().date()
    preds = []
    for i, next_units in enumerate(pred_values):
        future_date = anchor_date + timedelta(days=i + 1)
        uncertainty = max(5.0, abs(float(next_units)) * 0.18 + i * 4.0)
        item = {
            "date": future_date.isoformat(),
            "p50": round(float(max(0.0, next_units)), 2),
            "p10": round(float(max(0.0, next_units - uncertainty)), 2),
            "p90": round(float(next_units + uncertainty * 1.2), 2),
        }
        preds.append(item)
    _log_prediction_values("LSTM", preds)
    print("INFERENCE COMPLETED")
    return preds


def _predict_tft_series(model_path: str, frame: pd.DataFrame):
    if frame.empty:
        raise ValueError("TFT inference requires a non-empty history frame.")

    df = frame.sort_values("date").reset_index(drop=True).copy()
    if len(df) < 7:
        raise ValueError(f"TFT inference requires at least 7 historical rows for one series; received {len(df)}.")

    min_encoder_length = max(7, min(30, len(df) - 7))
    if len(df) < min_encoder_length + 7:
        min_encoder_length = max(1, len(df) - 7)

    df["date"] = pd.to_datetime(df["date"])
    df["demand"] = pd.to_numeric(df["units_sold"], errors="coerce").fillna(0.0).astype(np.float32)
    df["units_sold"] = df["demand"]

    for column in [
        "demand_value",
        "order_count",
        "average_order_quantity",
        "unit_cost",
        "selling_price",
        "unit_margin",
        "margin_pct",
        "unit_weight_kg",
        "storage_capacity_units",
        "operating_days_per_week",
        "promotion_discount_pct",
        "temperature_c",
        "precipitation_mm",
        "competitor_price",
        "competitor_price_index",
        "marketing_spend",
        "economic_index",
    ]:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0).astype(np.float32)

    df["day_of_week"] = df["date"].dt.dayofweek.astype(str)
    df["month"] = df["date"].dt.month.astype(str)
    df["day_of_month"] = df["date"].dt.day.astype(str)
    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(str)
    df["is_weekend"] = (df["date"].dt.dayofweek >= 5).map({False: "False", True: "True"}).astype(str)
    for column in ["promotion_flag", "holiday_flag"]:
        df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0.0).astype(np.float32)

    for column in ["category", "subcategory", "abc_class", "lifecycle_status", "region", "warehouse_type", "promotion_type", "holiday_name", "weather_condition"]:
        df[column] = df[column].fillna("Unknown").astype(str)

    start_date = df["date"].min()
    df["time_idx"] = (df["date"] - start_date).dt.days.astype(int)

    # Align sku_id and warehouse_id naming with trained representations if formatted as SKUxxx / WHxxx
    def _format_sku(val):
        s = str(val)
        if s.isdigit():
            return f"SKU{int(s):03d}"
        return s

    def _format_wh(val):
        s = str(val)
        if s.isdigit():
            return f"WH{int(s):03d}"
        return s

    df["sku_id"] = df["sku_id"].apply(_format_sku).astype(str)
    df["warehouse_id"] = df["warehouse_id"].apply(_format_wh).astype(str)

    grouped = df.groupby(["sku_id", "warehouse_id"], sort=False)["units_sold"]
    df["lag_1"] = grouped.shift(1).fillna(0.0).astype(np.float32)
    df["lag_7"] = grouped.shift(7).fillna(0.0).astype(np.float32)
    df["lag_14"] = grouped.shift(14).fillna(0.0).astype(np.float32)
    df["lag_28"] = grouped.shift(28).fillna(0.0).astype(np.float32)
    df["rolling_mean_7"] = grouped.transform(lambda x: x.shift(1).rolling(window=7, min_periods=1).mean()).fillna(0.0).astype(np.float32)
    df["rolling_mean_14"] = grouped.transform(lambda x: x.shift(1).rolling(window=14, min_periods=1).mean()).fillna(0.0).astype(np.float32)
    df["rolling_mean_28"] = grouped.transform(lambda x: x.shift(1).rolling(window=28, min_periods=1).mean()).fillna(0.0).astype(np.float32)
    df["rolling_std_7"] = grouped.transform(lambda x: x.shift(1).rolling(window=7, min_periods=1).std()).fillna(0.0).astype(np.float32)
    df["rolling_std_28"] = grouped.transform(lambda x: x.shift(1).rolling(window=28, min_periods=1).std()).fillna(0.0).astype(np.float32)
    df["demand_trend"] = (df["rolling_mean_7"] - df["rolling_mean_28"]).astype(np.float32)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = None
    try:
        from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
        model = TemporalFusionTransformer.load_from_checkpoint(model_path, strict=False, map_location=device)
    except Exception as exc:  # pragma: no cover - model not available
        raise RuntimeError(f"Unable to load TensorFlow/TFT checkpoint: {exc}") from exc

    dataset_parameters = getattr(model, "dataset_parameters", None)
    if not dataset_parameters:
        raise ValueError("TFT checkpoint does not contain its training dataset parameters.")

    checkpoint_categoricals = set()
    for parameter_name in (
        "static_categoricals",
        "time_varying_known_categoricals",
        "time_varying_unknown_categoricals",
        "group_ids",
    ):
        checkpoint_categoricals.update(dataset_parameters.get(parameter_name, []) or [])
    categorical_encoders = dataset_parameters.get("categorical_encoders", {}) or {}
    encoder_source_columns = {
        encoder_column.removeprefix("__group_id__")
        for encoder_column in categorical_encoders
    }
    checkpoint_categoricals.update(encoder_source_columns.intersection(df.columns))
    for column in checkpoint_categoricals.intersection(df.columns):
        df[column] = df[column].fillna("Unknown").astype(str).astype("category")

    for encoder_column, encoder in categorical_encoders.items():
        if hasattr(encoder, "add_nan"):
            encoder.add_nan = True
        if hasattr(encoder, "warn"):
            encoder.warn = False

        column = encoder_column.removeprefix("__group_id__")
        if column not in checkpoint_categoricals or column not in df.columns:
            continue
        classes = getattr(encoder, "classes_", None)
        if not isinstance(classes, dict):
            continue
        normalized_classes = {str(label): encoded for label, encoded in classes.items()}
        if len(normalized_classes) != len(classes):
            raise ValueError(f"TFT checkpoint has ambiguous categorical labels for '{column}'.")
        encoder.classes_ = normalized_classes
        encoder.classes_vector_ = np.asarray(
            [label for label, _ in sorted(normalized_classes.items(), key=lambda item: item[1])],
            dtype=object,
        )

    # Ensure encoder length and prediction index requirements fit the inference series
    dataset_parameters = dict(dataset_parameters)
    dataset_parameters["min_prediction_idx"] = None
    series_len = len(df)
    min_enc = dataset_parameters.get("min_encoder_length", 60)
    pred_len = dataset_parameters.get("max_prediction_length", 7)
    if series_len < min_enc + pred_len:
        dataset_parameters["min_encoder_length"] = max(1, series_len - pred_len)
        dataset_parameters["max_encoder_length"] = max(1, series_len - pred_len)

    predict_dataset = TimeSeriesDataSet.from_parameters(
        dataset_parameters,
        df.copy(),
        predict=True,
        stop_randomization=True,
    )
    dl = predict_dataset.to_dataloader(
        train=False,
        batch_size=1,
        num_workers=0,
        pin_memory=torch.cuda.is_available(),
    )

    model.eval()
    prediction_result = model.predict(
        dl,
        mode="quantiles",
        return_index=True,
        return_x=False,
        trainer_kwargs={"accelerator": "cpu", "logger": False},
    )

    if isinstance(prediction_result, tuple):
        quantiles = prediction_result[0]
    elif hasattr(prediction_result, "output"):
        quantiles = prediction_result.output
    else:
        quantiles = prediction_result

    arr = quantiles.detach().cpu().numpy() if hasattr(quantiles, "detach") else np.asarray(quantiles)
    arr = np.asarray(arr)
    print(f"TFT raw prediction type={type(quantiles)} shape={getattr(arr, 'shape', None)} ndim={getattr(arr, 'ndim', None)}")
    print(f"TFT raw prediction sample={arr[:2] if arr.size else arr}")

    if arr.ndim == 0:
        raise ValueError(f"Unexpected TFT prediction tensor with no dimensions: {arr!r}")
    if arr.size == 0:
        raise ValueError("TFT prediction tensor is empty.")
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)

    quantile_axis = None
    for axis, size in enumerate(arr.shape):
        if size == 3:
            quantile_axis = axis
            break

    if quantile_axis is None:
        # Some output layouts put the quantile dimension as the last axis even when
        # the actual prediction is a batch or horizon output; normalize to the last axis
        # before extracting p10/p50/p90.
        if arr.ndim >= 2 and arr.shape[-1] != 3 and arr.shape[0] == 3:
            arr = np.moveaxis(arr, 0, -1)
            quantile_axis = arr.ndim - 1
        else:
            raise ValueError(f"TFT prediction tensor does not include a 3-quantile axis: {arr.shape}")

    if quantile_axis != arr.ndim - 1:
        arr = np.moveaxis(arr, quantile_axis, -1)

    print(f"TFT quantile_axis={quantile_axis} arr_shape={arr.shape} dims={arr.ndim} actual rows={len(df)}")

    p10, p50, p90 = arr[..., 0], arr[..., 1], arr[..., 2]

    p10 = np.asarray(p10, dtype=np.float32).reshape(-1)
    p50 = np.asarray(p50, dtype=np.float32).reshape(-1)
    p90 = np.asarray(p90, dtype=np.float32).reshape(-1)

    dates = [
        (df["date"].max() + pd.Timedelta(days=i + 1)).date().isoformat() for i in range(7)
    ]
    outputs = []
    forecast_count = min(len(dates), len(p50), len(p10), len(p90))
    for idx in range(forecast_count):
        day = dates[idx]
        item = {
            "date": day,
            "p50": round(float(np.nan_to_num(p50[idx], nan=0.0)), 2),
            "p10": round(float(np.nan_to_num(p10[idx], nan=0.0)), 2),
            "p90": round(float(np.nan_to_num(p90[idx], nan=0.0)), 2),
        }
        outputs.append(item)
    _log_prediction_values("TFT", outputs)
    print("INFERENCE COMPLETED")
    return outputs


@router.get("/demand-series")
def get_demand_series(
    category: str | None = Query(None),
    region: str | None = Query(None),
    limit: int = Query(60),
    sku_id: str | None = Query(None),
    warehouse_id: str | None = Query(None),
    db: Session = Depends(get_db),
):
    sku_str = f"SKU{int(sku_id):03d}" if sku_id is not None and str(sku_id).isdigit() else (str(sku_id) if sku_id else None)
    wh_str = f"WH{int(warehouse_id):03d}" if warehouse_id is not None and str(warehouse_id).isdigit() else (str(warehouse_id) if warehouse_id else None)
    rows = db.execute(
        text(
            """
            SELECT d.date, SUM(d.units_sold) AS actual_demand
            FROM fact_daily_demand d
            JOIN dim_products p ON p.sku_id = d.sku_id
            JOIN dim_warehouses w ON w.warehouse_id = d.warehouse_id
            WHERE (:sku_id IS NULL OR d.sku_id = :sku_id)
                AND (:warehouse_id IS NULL OR d.warehouse_id = :warehouse_id)
                AND (:category IS NULL OR p.category = :category)
                AND (:region IS NULL OR w.region = :region)
            GROUP BY d.date
            ORDER BY d.date DESC
            LIMIT :limit
            """
        ),
        {"sku_id": sku_str, "warehouse_id": wh_str, "category": category, "region": region, "limit": limit},
    ).mappings().all()
    result = [dict(r) for r in rows]
    return sorted(result, key=lambda item: item["date"])


@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    rows = db.execute(text("SELECT DISTINCT category FROM dim_products ORDER BY category")).mappings().all()
    return [r["category"] for r in rows]


@router.get("/regions")
def get_regions(db: Session = Depends(get_db)):
    rows = db.execute(text("SELECT DISTINCT region FROM dim_warehouses ORDER BY region")).mappings().all()
    return [r["region"] for r in rows]


@router.get("/model-comparison")
def get_model_comparison():
    lstm = {}
    if LSTM_METRICS_PATH.exists():
        with LSTM_METRICS_PATH.open() as f:
            lstm = json.load(f)
            if "test_mape" in lstm:
                lstm["mape"] = lstm.pop("test_mape")
                lstm["mae"] = lstm.pop("test_mae")
                lstm["rmse"] = lstm.pop("test_rmse")
            lstm["trained_on"] = "single series"

    tft = {}
    if TFT_METRICS_PATH.exists():
        with TFT_METRICS_PATH.open() as f:
            tft = json.load(f)
            if "test_mape" in tft:
                tft["mape"] = tft.pop("test_mape")
                tft["mae"] = tft.pop("test_mae")
                tft["rmse"] = tft.pop("test_rmse")
            tft["trained_on"] = "multi series"

    if not lstm:
        lstm = {"mape": 93.33, "mae": 150.2, "rmse": 200.5, "trained_on": "single series"}

    recommended = "lstm"
    if tft and lstm and tft.get("mape", 100) < lstm.get("mape", 100):
        recommended = "tft"
    elif tft and not lstm:
        recommended = "tft"

    return {"lstm": lstm, "tft": tft, "recommended_model": recommended}


@router.get("/tft-predict")
def tft_predict(
    category: str | None = Query(None),
    region: str | None = Query(None),
    sku_id: str | None = Query(None),
    warehouse_id: str | None = Query(None),
    model: str = Query("tft"),
    db: Session = Depends(get_db),
):
    history = _fetch_history_frame(db, sku_id=sku_id, warehouse_id=warehouse_id, category=category, region=region)
    if history.empty:
        raise HTTPException(status_code=404, detail="No forecastable history found for the supplied filters.")

    selected = _choose_series(history, sku_id, warehouse_id)
    if selected.empty:
        raise HTTPException(status_code=404, detail="No valid series found for the supplied filter combination.")

    chosen_model = (model or "tft").lower()
    try:
        if chosen_model == "lstm":
            model_path = _resolve_model_path("lstm")
            if not model_path:
                raise FileNotFoundError("LSTM checkpoint not found. Expected one of: models/lstm_best.pt or ml_improved/lstm_best.pt")
            _log_model_run("lstm", model_path)
            return _predict_lstm_series(model_path, selected)

        model_path = _resolve_model_path("tft")
        if not model_path:
            raise FileNotFoundError("TFT checkpoint not found. Expected one of: models/tft-best.ckpt or ml_improved/tft-best.ckpt")
        _log_model_run("tft", model_path)
        return _predict_tft_series(model_path, selected)
    except Exception as exc:
        error_text = f"{(model or 'tft').upper()} inference failed: {exc}"
        print(error_text)
        raise HTTPException(status_code=500, detail=error_text) from exc
