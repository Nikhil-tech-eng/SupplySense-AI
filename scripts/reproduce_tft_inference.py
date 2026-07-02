import os, traceback, pandas as pd
os.chdir(r'C:\Users\nikhi\OneDrive\Desktop\JavaRoadmap\Projects\SupplySense')
import backend.routers.forecast as forecast

# Simulate one real series from the DB
rows = [
    {
        'date': '2024-01-01', 'sku_id': 1, 'warehouse_id': 1, 'units_sold': 100.0,
        'demand_value': 100.0, 'order_count': 5, 'average_order_quantity': 20.0,
        'category': 'Electronics', 'subcategory': 'Phones', 'abc_class': 'A', 'lifecycle_status': 'Active',
        'unit_cost': 400.0, 'selling_price': 500.0, 'unit_margin': 100.0, 'margin_pct': 0.2,
        'unit_weight_kg': 0.8, 'region': 'North America', 'warehouse_type': 'Distribution',
        'storage_capacity_units': 1000, 'operating_days_per_week': 7,
        'promotion_flag': 0, 'promotion_type': 'None', 'promotion_discount_pct': 0.0,
        'holiday_flag': 0, 'holiday_name': 'None', 'temperature_c': 21.0,
        'precipitation_mm': 0.0, 'weather_condition': 'Clear', 'competitor_price': 520.0,
        'competitor_price_index': 1.04, 'marketing_spend': 1000.0, 'economic_index': 100.0,
    }
]
for i in range(1, 60):
    prev = rows[-1]
    rows.append({
        **prev,
        'date': pd.Timestamp('2024-01-01') + pd.Timedelta(days=i),
        'units_sold': 100.0 + (i % 10) * 5,
        'demand_value': 100.0 + i,
    })

df = pd.DataFrame(rows)
df['date'] = pd.to_datetime(df['date'])
print('FRAME_ROWS', len(df))
try:
    out = forecast._predict_tft_series(forecast._resolve_model_path('tft'), df)
    print('OUT', out[:2])
except Exception:
    traceback.print_exc()
