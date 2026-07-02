"""Weather and feature correlations from fact_daily_features."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.db import get_db

router = APIRouter()

@router.get("/impact-analysis")
def weather_impact(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT f.weather_condition, ROUND(AVG(d.units_sold)::numeric, 2) AS avg_units_sold, ROUND(AVG(i.closing_inventory)::numeric, 2) AS avg_inventory,
               NULL::numeric AS avg_forecast, COUNT(*) AS record_count, ROUND(AVG(p.selling_price)::numeric, 2) AS avg_price
        FROM fact_daily_features f JOIN fact_daily_demand d USING (date, sku_id, warehouse_id) JOIN fact_daily_inventory i USING (date, sku_id, warehouse_id) JOIN dim_products p USING (sku_id)
        WHERE f.weather_condition IS NOT NULL GROUP BY f.weather_condition ORDER BY avg_units_sold DESC
    """)).mappings().all()
    return {"data": [dict(row) for row in rows], "note": "Historical weather-demand correlation from PostgreSQL.", "source": "fact_daily_features + fact_daily_demand"}

@router.get("/seasonal-impact")
def seasonal_impact(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT f.weather_condition, f.holiday_flag, ROUND(AVG(d.units_sold)::numeric, 2) AS avg_demand, ROUND(AVG(i.closing_inventory)::numeric, 2) AS avg_inventory, COUNT(*) AS record_count
        FROM fact_daily_features f JOIN fact_daily_demand d USING (date, sku_id, warehouse_id) JOIN fact_daily_inventory i USING (date, sku_id, warehouse_id)
        WHERE f.weather_condition IS NOT NULL GROUP BY f.weather_condition, f.holiday_flag ORDER BY avg_demand DESC
    """)).mappings().all()
    return [dict(row) for row in rows]

@router.get("/conditions-list")
def conditions_list(db: Session = Depends(get_db)):
    rows = db.execute(text("SELECT weather_condition, COUNT(*) AS count FROM fact_daily_features WHERE weather_condition IS NOT NULL GROUP BY weather_condition ORDER BY count DESC")).mappings().all()
    return [dict(row) for row in rows]

@router.get("/category-weather-matrix")
def category_weather(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT p.category, f.weather_condition, ROUND(AVG(d.units_sold)::numeric, 2) AS avg_demand, COUNT(*) AS records
        FROM fact_daily_features f JOIN fact_daily_demand d USING (date, sku_id, warehouse_id) JOIN dim_products p USING (sku_id)
        WHERE f.weather_condition IS NOT NULL GROUP BY p.category, f.weather_condition ORDER BY p.category, avg_demand DESC
    """)).mappings().all()
    return [dict(row) for row in rows]
