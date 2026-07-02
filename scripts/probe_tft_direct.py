import pandas as pd

from backend.db import SessionLocal
from backend.routers.forecast import _fetch_history_frame, _choose_series, _predict_tft_series, _resolve_model_path

if __name__ == '__main__':
    db = SessionLocal()
    try:
        history = _fetch_history_frame(db, limit=365, sku_id=1, warehouse_id=1)
        print('HISTORY_ROWS', len(history))
        selected = _choose_series(history, 1, 1)
        print('SELECTED_ROWS', len(selected))
        model_path = _resolve_model_path('tft')
        print('MODEL_PATH', model_path)
        result = _predict_tft_series(model_path, selected)
        print('RESULT_COUNT', len(result))
        print(result[:3])
    finally:
        db.close()
