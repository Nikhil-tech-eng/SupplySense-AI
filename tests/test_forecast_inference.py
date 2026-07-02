from datetime import date, timedelta

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sklearn.preprocessing import LabelEncoder

from backend.main import app
import backend.routers.forecast as forecast


client = TestClient(app)


def _build_history(days: int = 40):
    start = date(2024, 1, 1)
    rows = []
    for offset in range(days):
        d = start + timedelta(days=offset)
        rows.append(
            {
                "date": d,
                "sku_id": 101,
                "warehouse_id": 7,
                "units_sold": 120 + (offset % 10) * 7,
                "category": "Electronics",
                "subcategory": "Phones",
                "selling_price": 499.0,
                "unit_cost": 320.0,
                "unit_margin": 179.0,
                "abc_class": "A",
                "lifecycle_status": "Mature",
                "region": "North America",
                "warehouse_type": "Distribution",
                "storage_capacity_units": 5000,
                "operating_days_per_week": 7,
                "promotion_flag": 0,
                "promotion_type": "None",
                "promotion_discount_pct": 0.0,
                "holiday_flag": 0,
                "holiday_name": "None",
                "temperature_c": 22.0,
                "precipitation_mm": 1.0,
                "weather_condition": "Clear",
                "competitor_price": 510.0,
                "competitor_price_index": 1.02,
                "marketing_spend": 1200.0,
                "economic_index": 101.0,
            }
        )
    return pd.DataFrame(rows)


def test_model_comparison_uses_existing_metrics(monkeypatch):
    monkeypatch.setattr(forecast, "LSTM_METRICS_PATH", forecast.PROJECT_ROOT / "models" / "lstm_metrics.json")
    monkeypatch.setattr(forecast, "TFT_METRICS_PATH", forecast.PROJECT_ROOT / "models" / "tft_metrics.json")
    payload = forecast.get_model_comparison()
    assert set(payload.keys()) == {"lstm", "tft", "recommended_model"}
    assert payload["recommended_model"] in {"lstm", "tft"}


def test_forecast_predict_endpoint_returns_7_day_contract(monkeypatch):
    monkeypatch.setattr(forecast, "_fetch_history_frame", lambda *args, **kwargs: _build_history())
    monkeypatch.setattr(forecast, "_choose_series", lambda df, sku_id, warehouse_id: df)
    monkeypatch.setattr(forecast, "_resolve_model_path", lambda *args, **kwargs: None)

    for model_query in ("TFT", "LSTM"):
        response = client.get(f"/api/forecast/tft-predict?category=Electronics&region=North%20America&model={model_query}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 7
        for item in data:
            assert {"date", "p50", "p10", "p90"}.issubset(item.keys())
            assert item["p10"] <= item["p50"] <= item["p90"]


def test_tft_checkpoint_numeric_categories_reuse_numeric_labels():
    encoder = LabelEncoder()
    encoder.classes_ = np.array([7, 11, 15], dtype=int)

    series = pd.Series(["7", "11", "15", "Unknown"]).copy()
    normalized = forecast._coerce_tft_categorical_values(series, encoder)

    assert normalized.tolist() == [7, 11, 15, "Unknown"]
    assert normalized.dtype == object or pd.api.types.is_integer_dtype(normalized)
