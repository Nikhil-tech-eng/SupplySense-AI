"""
backend/routers/dashboard.py
Executive Dashboard KPIs — all data from PostgreSQL.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.db import get_db

router = APIRouter()


@router.get("/kpis")
def get_kpis(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT
            (SELECT COALESCE(SUM(inventory_value), 0) FROM fact_daily_inventory)
                AS total_inventory_value,
            (SELECT COUNT(*) FROM fact_purchase_orders)
                AS total_orders,
            (SELECT ROUND(
                COUNT(*) FILTER (WHERE on_time_flag = 1)
                * 100.0 / NULLIF(COUNT(*), 0), 2)
             FROM fact_purchase_orders)
                AS avg_service_level,
            (SELECT ROUND(AVG((on_time_flag = 0)::int)::numeric * 100, 2) FROM fact_purchase_orders)
                AS late_delivery_risk_pct,
            (SELECT COUNT(*) FROM dim_suppliers)
                AS total_suppliers,
            (SELECT ROUND(AVG(reliability_score)::numeric, 2) FROM dim_suppliers)
                AS avg_supplier_score,
            (SELECT p.category FROM fact_daily_demand d
             JOIN dim_products p ON p.sku_id = d.sku_id
             GROUP BY p.category ORDER BY SUM(d.units_sold) DESC LIMIT 1)
                AS top_category,
            (SELECT COALESCE(SUM(units_sold), 0) FROM fact_daily_demand)
                AS total_demand_units,
            (SELECT COUNT(*) FROM dim_products)
                AS total_skus,
            (SELECT ROUND(AVG(margin_pct)::numeric, 2) FROM dim_products)
                AS avg_profit_margin
    """)).mappings().one()

    return dict(rows)


@router.get("/demand-trend")
def get_demand_trend(db: Session = Depends(get_db)):
    rows = db.execute(text("""
         SELECT date, SUM(units_sold) AS total_demand
         FROM fact_daily_demand GROUP BY date ORDER BY date
        LIMIT 90
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/top-categories")
def get_top_categories(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT p.category, SUM(d.units_sold) AS total_quantity,
             COALESCE(SUM(d.demand_value), 0) AS total_sales
         FROM fact_daily_demand d JOIN dim_products p ON p.sku_id = d.sku_id
         GROUP BY p.category
        ORDER BY total_quantity DESC
        LIMIT 10
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/regional-demand")
def get_regional_demand(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT w.region, SUM(d.units_sold) AS total_demand,
             ROUND(AVG((i.stockout_flag IS TRUE)::int)::numeric * 100, 2) AS risk_score
         FROM fact_daily_demand d JOIN dim_warehouses w ON w.warehouse_id = d.warehouse_id
         LEFT JOIN fact_daily_inventory i ON i.date = d.date AND i.sku_id = d.sku_id AND i.warehouse_id = d.warehouse_id
         GROUP BY w.region
        ORDER BY total_demand DESC
    """)).mappings().all()
    return [dict(r) for r in rows]
