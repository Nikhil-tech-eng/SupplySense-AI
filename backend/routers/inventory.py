"""
backend/routers/inventory.py
Inventory summary, stock distribution, ABC analysis, low stock alerts.
"""
import os
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.db import get_db

router = APIRouter()


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT
            COUNT(DISTINCT sku_id) AS total_skus,
            COALESCE(SUM(closing_inventory), 0) AS total_stock,
            SUM(CASE WHEN LOWER(stock_status) = 'low' THEN 1 ELSE 0 END) AS low_stock_count,
            SUM(CASE WHEN LOWER(stock_status) = 'excess' THEN 1 ELSE 0 END) AS excess_stock_count,
            SUM(CASE WHEN LOWER(stock_status) = 'optimal' THEN 1 ELSE 0 END) AS optimal_count,
            ROUND(AVG(safety_stock)::numeric, 2)                          AS avg_safety_stock,
            COALESCE(SUM(inventory_value), 0) AS total_inventory_value
        FROM fact_daily_inventory
    """)).mappings().one()
    return dict(row)


@router.get("/stock-status-distribution")
def get_stock_status(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT stock_status,
               COUNT(*)                   AS count,
             SUM(closing_inventory) AS total_units
         FROM fact_daily_inventory
        GROUP BY stock_status
        ORDER BY count DESC
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/abc-analysis")
def get_abc_analysis(db: Session = Depends(get_db)):
    rows = db.execute(text("""
         SELECT p.category, COALESCE(SUM(i.units_sold * p.selling_price), 0) AS revenue,
             COUNT(DISTINCT i.sku_id) AS product_count
         FROM fact_daily_inventory i JOIN dim_products p ON p.sku_id = i.sku_id
         GROUP BY p.category
        ORDER BY revenue DESC
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/records")
def get_inventory_records(
    status: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """Return bounded inventory rows with their database identity for dashboard drill-downs."""
    rows = db.execute(text("""
    SELECT
        i.date,
            i.sku_id,
            p.product_name,
            i.warehouse_id,
            i.closing_inventory AS current_stock,
            i.safety_stock,
            i.units_sold AS avg_daily_sales,
            i.inventory_value,
            i.stock_status
        FROM fact_daily_inventory i
        JOIN dim_products p ON p.sku_id = i.sku_id
        WHERE (:status IS NULL OR LOWER(stock_status) = LOWER(:status))
        ORDER BY i.date DESC, i.sku_id, i.warehouse_id
        LIMIT :limit OFFSET :offset
    """), {
        "status": status,
        "limit": limit,
        "offset": offset,
    }).mappings().all()
    return [dict(row) for row in rows]


@router.get("/low-stock-items")
def get_low_stock(db: Session = Depends(get_db)):
    rows = db.execute(text("""
           SELECT sku_id, warehouse_id,
               ROUND(AVG(closing_inventory)::numeric, 2) AS avg_stock,
               ROUND(AVG(safety_stock)::numeric, 2)     AS safety_stock,
               ROUND(AVG(units_sold)::numeric, 2)       AS avg_daily_sales,
               stock_status
        FROM fact_daily_inventory
        WHERE LOWER(stock_status) = 'low'
        GROUP BY sku_id, warehouse_id, stock_status
        ORDER BY avg_stock ASC
        LIMIT 20
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/seasonality-trend")
def get_seasonality(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT f.weather_condition,
               ROUND(AVG(units_sold)::numeric, 2)        AS avg_units_sold,
             ROUND(AVG(i.closing_inventory)::numeric, 2) AS avg_inventory,
             NULL::numeric AS avg_forecast
         FROM fact_daily_inventory i JOIN fact_daily_features f USING (date, sku_id, warehouse_id)
         GROUP BY f.weather_condition ORDER BY f.weather_condition
    """)).mappings().all()
    return [dict(r) for r in rows]
