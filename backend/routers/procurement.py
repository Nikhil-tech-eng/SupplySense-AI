"""
backend/routers/procurement.py
Procurement analytics: delivery, spend, monthly trends.
"""
import os
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.db import get_db

router = APIRouter()


@router.get("/delivery-analysis")
def get_delivery_analysis(db: Session = Depends(get_db)):
    rows = db.execute(text("""
         SELECT order_status AS shipping_mode, COUNT(*) AS total_orders,
             ROUND(AVG(lead_time_days)::numeric, 2) AS avg_delay,
               COUNT(*) FILTER (WHERE on_time_flag = 0) AS late_count,
               ROUND((COUNT(*) FILTER (WHERE on_time_flag = 0) * 100.0 / NULLIF(COUNT(*), 0))::numeric, 1) AS late_pct,
             ROUND(AVG(total_order_value)::numeric, 2) AS avg_order_value
         FROM fact_purchase_orders GROUP BY order_status
        ORDER BY late_pct ASC
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/spend-by-category")
def get_spend_by_category(db: Session = Depends(get_db)):
    rows = db.execute(text("""
         SELECT p.category, ROUND(SUM(po.total_order_value)::numeric, 2) AS total_spend,
             COUNT(*) AS order_count, ROUND(AVG(p.margin_pct)::numeric, 2) AS avg_margin
         FROM fact_purchase_orders po JOIN dim_products p ON p.sku_id = po.sku_id
         GROUP BY p.category
        ORDER BY total_spend DESC
        LIMIT 10
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/monthly-spend")
def get_monthly_spend(db: Session = Depends(get_db)):
    rows = db.execute(text("""
         SELECT EXTRACT(MONTH FROM order_date)::int AS order_month,
             EXTRACT(QUARTER FROM order_date)::int AS order_quarter,
             ROUND(SUM(total_order_value)::numeric, 2) AS monthly_sales,
             NULL::numeric AS monthly_profit, COUNT(*) AS order_count
         FROM fact_purchase_orders
         GROUP BY EXTRACT(MONTH FROM order_date), EXTRACT(QUARTER FROM order_date)
         ORDER BY order_month
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/delivery-status")
def get_delivery_status(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT order_status AS delivery_status,
               COUNT(*) AS count,
               ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct
        FROM fact_purchase_orders GROUP BY order_status
        ORDER BY count DESC
    """)).mappings().all()
    return [dict(r) for r in rows]
