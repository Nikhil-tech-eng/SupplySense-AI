"""Pydantic contracts for authoritative warehouse records and API projections."""
from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class ProductRecord(BaseModel):
    sku_id: int
    sku_code: str
    product_name: str
    category: str | None = None
    subcategory: str | None = None
    unit_cost: Decimal | None = None
    selling_price: Decimal | None = None
    unit_margin: Decimal | None = None
    margin_pct: Decimal | None = None
    abc_class: str | None = None
    lifecycle_status: str | None = None
    shelf_life_days: int | None = None
    is_perishable: bool | None = None
    unit_weight_kg: Decimal | None = None
    created_date: date | None = None


class WarehouseRecord(BaseModel):
    warehouse_id: int
    warehouse_code: str
    warehouse_name: str
    region: str | None = None
    city: str | None = None
    state: str | None = None
    warehouse_type: str | None = None
    storage_capacity_units: int | None = None
    operating_days_per_week: int | None = None
    latitude: float | None = None
    longitude: float | None = None
    opening_date: date | None = None


class SupplierRecord(BaseModel):
    supplier_id: int
    supplier_code: str
    supplier_name: str
    supplier_type: str | None = None
    country: str | None = None
    city: str | None = None
    state_or_region: str | None = None
    average_lead_time_days: float | None = None
    minimum_order_quantity: float | None = None
    reliability_score: float | None = None
    quality_score: float | None = None
    on_time_delivery_pct: float | None = None
    payment_terms_days: int | None = None
    active_status: bool | None = None


class DailyDemandRecord(BaseModel):
    date: date
    sku_id: int
    warehouse_id: int
    units_sold: int | None = None
    demand_value: Decimal | None = None
    order_count: int | None = None
    average_order_quantity: float | None = None


class DailyInventoryRecord(BaseModel):
    date: date
    sku_id: int
    warehouse_id: int
    opening_inventory: int | None = None
    inbound_units: int | None = None
    units_sold: int | None = None
    closing_inventory: int | None = None
    inventory_turnover: float | None = None
    days_of_inventory: float | None = None
    stockout_flag: bool | None = None
    stockout_units: int | None = None
    inventory_value: Decimal | None = None
    safety_stock: int | None = None
    reorder_point: int | None = None
    stock_status: str | None = None


class PurchaseOrderRecord(BaseModel):
    po_id: int
    order_date: date | None = None
    expected_delivery_date: date | None = None
    actual_delivery_date: date | None = None
    sku_id: int | None = None
    warehouse_id: int | None = None
    supplier_id: int | None = None
    ordered_units: int | None = None
    received_units: int | None = None
    unit_cost: Decimal | None = None
    total_order_value: Decimal | None = None
    order_status: str | None = None
    on_time_flag: bool | None = None
    lead_time_days: int | None = None
    payment_terms_days: int | None = None
