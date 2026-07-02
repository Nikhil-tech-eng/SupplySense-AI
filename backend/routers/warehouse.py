"""Warehouse digital twin analytics from daily inventory facts."""
import os
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.db import get_db

router = APIRouter()


@router.get("/occupancy-by-region")
def occupancy_by_region(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT w.region, w.warehouse_code,
               ROUND(AVG(i.closing_inventory)::numeric, 2) AS avg_stock,
               ROUND(AVG(i.safety_stock)::numeric, 2) AS safety_stock,
               COUNT(DISTINCT i.sku_id) AS product_count,
               COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'low') AS low_stock_items,
               COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'excess') AS excess_items,
               COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'optimal') AS optimal_items
        FROM fact_daily_inventory i JOIN dim_warehouses w USING (warehouse_id)
        GROUP BY w.region, w.warehouse_code ORDER BY w.region, w.warehouse_code
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/stock-by-store")
def stock_by_store(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT w.warehouse_code, COUNT(DISTINCT i.sku_id) AS sku_count,
               SUM(i.closing_inventory) AS total_units,
               ROUND(AVG(i.closing_inventory)::numeric, 0) AS avg_stock_per_sku,
               ROUND(AVG(i.closing_inventory / NULLIF(i.safety_stock, 0))::numeric, 2) AS stock_health_ratio,
               COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'low') AS low_count,
               COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'excess') AS excess_count,
               COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'optimal') AS optimal_count
        FROM fact_daily_inventory i JOIN dim_warehouses w USING (warehouse_id)
        GROUP BY w.warehouse_code ORDER BY w.warehouse_code
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get("/kpis")
def warehouse_kpis(db: Session = Depends(get_db)):
    row = db.execute(text("""
        SELECT COUNT(DISTINCT warehouse_id) AS total_stores, COUNT(DISTINCT sku_id) AS total_skus,
               COUNT(*) AS total_records,
               COUNT(*) FILTER (WHERE LOWER(stock_status) = 'low') AS total_low_stock,
               COUNT(*) FILTER (WHERE LOWER(stock_status) = 'excess') AS total_excess,
               COUNT(*) FILTER (WHERE LOWER(stock_status) = 'optimal') AS total_optimal,
               ROUND(AVG(closing_inventory / NULLIF(safety_stock, 0))::numeric, 2) AS avg_health_ratio
        FROM fact_daily_inventory
    """)).mappings().one()
    return dict(row)


@router.get("/transfer-suggestions")
def transfer_suggestions(db: Session = Depends(get_db)):
    """Find real transfer opportunities: store with most excess vs most low stock."""
    result = db.execute(text("""
        WITH store_stats AS (
            SELECT w.warehouse_code, w.region,
                COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'low') AS low_count,
                COUNT(*) FILTER (WHERE LOWER(i.stock_status) = 'excess') AS excess_count
            FROM fact_daily_inventory i JOIN dim_warehouses w USING (warehouse_id)
            GROUP BY w.warehouse_code, w.region
        )
        SELECT
            (SELECT warehouse_code FROM store_stats ORDER BY excess_count DESC LIMIT 1) AS source_warehouse,
            (SELECT region FROM store_stats ORDER BY excess_count DESC LIMIT 1) AS source_region,
            (SELECT excess_count FROM store_stats ORDER BY excess_count DESC LIMIT 1) AS source_excess_skus,
            (SELECT warehouse_code FROM store_stats ORDER BY low_count DESC LIMIT 1) AS destination_warehouse,
            (SELECT region FROM store_stats ORDER BY low_count DESC LIMIT 1) AS dest_region,
            (SELECT low_count FROM store_stats ORDER BY low_count DESC LIMIT 1) AS dest_low_skus
    """)).mappings().one()
    return dict(result)


@router.get("/grid-sample")
def grid_sample(db: Session = Depends(get_db)):
    """Return a sample of inventory records for the warehouse grid visualization."""
    rows = db.execute(text("""
        SELECT w.warehouse_code, i.sku_id, p.category,
            i.closing_inventory AS inventory_level, i.safety_stock, i.stock_status,
            ROUND((i.closing_inventory::numeric / NULLIF(i.safety_stock::numeric, 0)), 2) AS health_ratio
        FROM fact_daily_inventory i JOIN dim_warehouses w USING (warehouse_id)
        JOIN dim_products p USING (sku_id)
        ORDER BY w.warehouse_code, i.sku_id
        LIMIT 200
    """)).mappings().all()
    return [dict(r) for r in rows]
