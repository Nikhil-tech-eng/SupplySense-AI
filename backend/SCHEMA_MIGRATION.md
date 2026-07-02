# SupplySense schema migration

The backend now treats the validated PostgreSQL warehouse tables as read-only
application data. `backend/db.py` verifies their presence and never creates,
drops, or loads warehouse tables.

## Mapping

| Old concept | Authoritative replacement | Semantic rule |
| --- | --- | --- |
| `fact_orders` | `fact_purchase_orders` | Purchase-order counts, values, received units, status, and on-time delivery use PO fields. |
| `fact_demand_daily` | `fact_daily_demand` | Demand uses `date`, `sku_id`, `warehouse_id`, and authoritative `units_sold`. |
| `fact_inventory` | `fact_daily_inventory` | Inventory uses `closing_inventory`, `inbound_units`, `inventory_value`, stock controls, and status. |
| old product master | `dim_products` | Product/category/price joins use `sku_id`; `category_name` is not inferred. |
| old store fields | `dim_warehouses` | Warehouse code and region joins use `warehouse_id`; no store surrogate is invented. |
| old supplier scorecard | `dim_suppliers` | Supplier identity and reliability use authoritative supplier fields. |
| old supplier-product relation | `bridge_supplier_sku` | Supplier SKU cost, lead time, MOQ, fill rate, and defects use bridge rows. |
| old weather/promotion fields | `fact_daily_features` | Weather, promotion, holiday, competitor, marketing, and economic fields come from daily features. |

There is no direct replacement for old shipping modes, customer/order-region
fields, sales profit ratios, seasonality labels, or demand forecasts. Endpoints
use semantically valid PO status, warehouse region, product margin, or feature
fields where available and do not fabricate values for the rest.

`fact_daily_inventory.units_sold` is not used as the demand source; demand
queries use `fact_daily_demand.units_sold`. The inventory fact remains available
for inventory state and reconciliation queries.
