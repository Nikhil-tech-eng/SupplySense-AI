"""SQLAlchemy mappings for the validated SupplySense warehouse schema.

These classes describe existing PostgreSQL tables only; they do not create or
mutate the warehouse schema.
"""
from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class DimProduct(Base):
    __tablename__ = "dim_products"
    sku_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku_code: Mapped[str] = mapped_column(String)
    product_name: Mapped[str] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    subcategory: Mapped[str | None] = mapped_column(String)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric)
    selling_price: Mapped[Decimal | None] = mapped_column(Numeric)
    unit_margin: Mapped[Decimal | None] = mapped_column(Numeric)
    margin_pct: Mapped[Decimal | None] = mapped_column(Numeric)
    abc_class: Mapped[str | None] = mapped_column(String)
    lifecycle_status: Mapped[str | None] = mapped_column(String)
    shelf_life_days: Mapped[int | None] = mapped_column(Integer)
    is_perishable: Mapped[bool | None] = mapped_column(Boolean)
    unit_weight_kg: Mapped[Decimal | None] = mapped_column(Numeric)
    created_date: Mapped[date | None] = mapped_column(Date)


class DimWarehouse(Base):
    __tablename__ = "dim_warehouses"
    warehouse_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    warehouse_code: Mapped[str] = mapped_column(String)
    warehouse_name: Mapped[str] = mapped_column(String)
    region: Mapped[str | None] = mapped_column(String)
    city: Mapped[str | None] = mapped_column(String)
    state: Mapped[str | None] = mapped_column(String)
    warehouse_type: Mapped[str | None] = mapped_column(String)
    storage_capacity_units: Mapped[int | None] = mapped_column(Integer)
    operating_days_per_week: Mapped[int | None] = mapped_column(Integer)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    opening_date: Mapped[date | None] = mapped_column(Date)


class DimSupplier(Base):
    __tablename__ = "dim_suppliers"
    supplier_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_code: Mapped[str] = mapped_column(String)
    supplier_name: Mapped[str] = mapped_column(String)
    supplier_type: Mapped[str | None] = mapped_column(String)
    country: Mapped[str | None] = mapped_column(String)
    city: Mapped[str | None] = mapped_column(String)
    state_or_region: Mapped[str | None] = mapped_column(String)
    average_lead_time_days: Mapped[float | None] = mapped_column(Float)
    minimum_order_quantity: Mapped[float | None] = mapped_column(Float)
    reliability_score: Mapped[float | None] = mapped_column(Float)
    quality_score: Mapped[float | None] = mapped_column(Float)
    on_time_delivery_pct: Mapped[float | None] = mapped_column(Float)
    payment_terms_days: Mapped[int | None] = mapped_column(Integer)
    active_status: Mapped[bool | None] = mapped_column(Boolean)


class BridgeSupplierSku(Base):
    __tablename__ = "bridge_supplier_sku"
    supplier_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sku_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_priority: Mapped[int | None] = mapped_column(Integer)
    supplier_unit_cost: Mapped[Decimal | None] = mapped_column(Numeric)
    lead_time_days: Mapped[int | None] = mapped_column(Integer)
    minimum_order_quantity: Mapped[float | None] = mapped_column(Float)
    fill_rate_pct: Mapped[float | None] = mapped_column(Float)
    defect_rate_pct: Mapped[float | None] = mapped_column(Float)
    active_relationship: Mapped[bool | None] = mapped_column(Boolean)


class FactDailyDemand(Base):
    __tablename__ = "fact_daily_demand"
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    sku_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    warehouse_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    units_sold: Mapped[int | None] = mapped_column(Integer)
    demand_value: Mapped[Decimal | None] = mapped_column(Numeric)
    order_count: Mapped[int | None] = mapped_column(Integer)
    average_order_quantity: Mapped[float | None] = mapped_column(Float)


class FactDailyInventory(Base):
    __tablename__ = "fact_daily_inventory"
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    sku_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    warehouse_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opening_inventory: Mapped[int | None] = mapped_column(Integer)
    inbound_units: Mapped[int | None] = mapped_column(Integer)
    units_sold: Mapped[int | None] = mapped_column(Integer)
    closing_inventory: Mapped[int | None] = mapped_column(Integer)
    inventory_turnover: Mapped[float | None] = mapped_column(Float)
    days_of_inventory: Mapped[float | None] = mapped_column(Float)
    stockout_flag: Mapped[bool | None] = mapped_column(Boolean)
    stockout_units: Mapped[int | None] = mapped_column(Integer)
    inventory_value: Mapped[Decimal | None] = mapped_column(Numeric)
    safety_stock: Mapped[int | None] = mapped_column(Integer)
    reorder_point: Mapped[int | None] = mapped_column(Integer)
    stock_status: Mapped[str | None] = mapped_column(String)


class FactDailyFeatures(Base):
    __tablename__ = "fact_daily_features"
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    sku_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    warehouse_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    promotion_flag: Mapped[bool | None] = mapped_column(Boolean)
    promotion_type: Mapped[str | None] = mapped_column(String)
    promotion_discount_pct: Mapped[float | None] = mapped_column(Float)
    holiday_flag: Mapped[bool | None] = mapped_column(Boolean)
    holiday_name: Mapped[str | None] = mapped_column(String)
    temperature_c: Mapped[float | None] = mapped_column(Float)
    precipitation_mm: Mapped[float | None] = mapped_column(Float)
    weather_condition: Mapped[str | None] = mapped_column(String)
    competitor_price: Mapped[Decimal | None] = mapped_column(Numeric)
    competitor_price_index: Mapped[float | None] = mapped_column(Float)
    marketing_spend: Mapped[Decimal | None] = mapped_column(Numeric)
    economic_index: Mapped[float | None] = mapped_column(Float)


class FactPurchaseOrder(Base):
    __tablename__ = "fact_purchase_orders"
    po_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_date: Mapped[date | None] = mapped_column(Date)
    expected_delivery_date: Mapped[date | None] = mapped_column(Date)
    actual_delivery_date: Mapped[date | None] = mapped_column(Date)
    sku_id: Mapped[int | None] = mapped_column(Integer)
    warehouse_id: Mapped[int | None] = mapped_column(Integer)
    supplier_id: Mapped[int | None] = mapped_column(Integer)
    ordered_units: Mapped[int | None] = mapped_column(Integer)
    received_units: Mapped[int | None] = mapped_column(Integer)
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric)
    total_order_value: Mapped[Decimal | None] = mapped_column(Numeric)
    order_status: Mapped[str | None] = mapped_column(String)
    on_time_flag: Mapped[bool | None] = mapped_column(Boolean)
    lead_time_days: Mapped[int | None] = mapped_column(Integer)
    payment_terms_days: Mapped[int | None] = mapped_column(Integer)
