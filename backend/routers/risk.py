"""Risk analytics from authoritative supplier, purchase-order, and inventory facts."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.db import get_db

router = APIRouter()

@router.get("/overview")
def risk_overview(db: Session = Depends(get_db)):
    row = db.execute(text("""
        WITH delivery AS (SELECT AVG((on_time_flag = 0)::int) AS late_risk_avg, AVG((on_time_flag = 0)::int) * 100 AS late_pct FROM fact_purchase_orders),
        suppliers AS (SELECT COUNT(*) FILTER (WHERE reliability_score < 35) AS critical_count, COUNT(*) FILTER (WHERE reliability_score < 50) AS high_risk_count, COUNT(*) AS total, COUNT(*) FILTER (WHERE reliability_score < 50) * 100.0 / NULLIF(COUNT(*), 0) AS high_risk_pct FROM dim_suppliers),
        inventory AS (SELECT AVG((LOWER(stock_status) = 'low')::int) * 100 AS low_stock_pct FROM fact_daily_inventory),
        regions AS (SELECT COUNT(*) AS regions_at_risk FROM (SELECT w.region FROM fact_purchase_orders po JOIN dim_warehouses w USING (warehouse_id) GROUP BY w.region HAVING AVG((po.on_time_flag = 0)::int) * 100 > 50) r)
        SELECT d.late_risk_avg, d.late_pct, s.critical_count, s.high_risk_count, s.high_risk_pct, i.low_stock_pct, r.regions_at_risk,
               ROUND((d.late_risk_avg * 40 + (s.high_risk_pct / 100) * 35 + (i.low_stock_pct / 100) * 25)::numeric, 1) AS overall_risk_score
        FROM delivery d, suppliers s, inventory i, regions r
    """)).mappings().one()
    return dict(row)

@router.get("/matrix-data")
def risk_matrix(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT 'Supplier Risk' AS risk_type, COUNT(*) * 100.0 / NULLIF((SELECT COUNT(*) FROM dim_suppliers), 0) AS probability_score, AVG(100.0 - reliability_score) AS impact_score FROM dim_suppliers WHERE reliability_score < 50
        UNION ALL SELECT 'Delivery Risk', AVG((on_time_flag = 0)::int) * 100, AVG(lead_time_days) * 10 FROM fact_purchase_orders
        UNION ALL SELECT 'Inventory Risk', AVG((LOWER(stock_status) = 'low')::int) * 100, AVG(CASE WHEN LOWER(stock_status) = 'low' THEN 80 ELSE 20 END) FROM fact_daily_inventory
    """)).mappings().all()
    return [dict(row) for row in rows]

@router.get("/critical-alerts")
def critical_alerts(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT supplier_id, supplier_name, reliability_score, quality_score, on_time_delivery_pct, average_lead_time_days, minimum_order_quantity, active_status
        FROM dim_suppliers WHERE reliability_score < 35 ORDER BY reliability_score LIMIT 10
    """)).mappings().all()
    return [dict(row) for row in rows]

@router.get("/supplier-distribution")
def supplier_distribution(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT supplier_id, supplier_name, reliability_score, quality_score, on_time_delivery_pct, average_lead_time_days, minimum_order_quantity, active_status,
               CASE WHEN reliability_score >= 75 THEN 'Low' WHEN reliability_score >= 50 THEN 'Medium' WHEN reliability_score >= 35 THEN 'High' ELSE 'Critical' END AS risk_level
        FROM dim_suppliers ORDER BY reliability_score
    """)).mappings().all()
    return [dict(row) for row in rows]
