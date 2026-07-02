"""Purchase-order logistics analytics."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.db import get_db

router = APIRouter()

@router.get("/shipping-summary")
def shipping_summary(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT order_status AS shipping_mode, COUNT(*) AS total_shipments,
               ROUND(AVG(lead_time_days)::numeric, 2) AS avg_actual_days,
               ROUND(AVG((expected_delivery_date - order_date)::numeric), 2) AS avg_scheduled_days,
               ROUND(AVG(lead_time_days)::numeric, 2) AS avg_delay,
               COUNT(*) FILTER (WHERE on_time_flag = 0) AS late_count,
               ROUND((COUNT(*) FILTER (WHERE on_time_flag = 0) * 100.0 / NULLIF(COUNT(*), 0))::numeric, 1) AS late_pct
        FROM fact_purchase_orders GROUP BY order_status ORDER BY total_shipments DESC
    """)).mappings().all()
    return [dict(row) for row in rows]

@router.get("/regional-performance")
def regional_performance(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT w.region, w.state, COUNT(*) AS shipment_count,
               ROUND(AVG(po.lead_time_days)::numeric, 2) AS avg_delay,
               ROUND((COUNT(*) FILTER (WHERE po.on_time_flag = 0) * 100.0 / NULLIF(COUNT(*), 0))::numeric, 1) AS late_pct
        FROM fact_purchase_orders po JOIN dim_warehouses w USING (warehouse_id)
        GROUP BY w.region, w.state ORDER BY shipment_count DESC LIMIT 15
    """)).mappings().all()
    return [dict(row) for row in rows]

@router.get("/delay-distribution")
def delay_distribution(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT lead_time_days AS actual_delay_days, COUNT(*) AS order_count
        FROM fact_purchase_orders GROUP BY lead_time_days ORDER BY lead_time_days
    """)).mappings().all()
    return [dict(row) for row in rows]

@router.get("/kpis")
def logistics_kpis(db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT COUNT(*) AS total_shipments, ROUND(AVG(lead_time_days)::numeric, 2) AS avg_delay_days,
               ROUND((COUNT(*) FILTER (WHERE on_time_flag = 0) * 100.0 / NULLIF(COUNT(*), 0))::numeric, 2) AS late_delivery_pct,
               ROUND(AVG(lead_time_days)::numeric, 2) AS avg_shipping_days,
               ROUND(AVG((expected_delivery_date - order_date)::numeric), 2) AS avg_scheduled_days,
               COUNT(DISTINCT warehouse_id) AS total_regions, COUNT(DISTINCT supplier_id) AS total_countries
        FROM fact_purchase_orders
    """)).mappings().one()
    return dict(row)
