from sqlalchemy import text
from backend.db import engine

with engine.connect() as c:
    queries = {
        "fact_daily_inventory rows":
            "SELECT COUNT(*) FROM fact_daily_inventory",

        "fact_daily_inventory distinct sku_id":
            "SELECT COUNT(DISTINCT sku_id) FROM fact_daily_inventory",

        "dim_products rows":
            "SELECT COUNT(*) FROM dim_products",

        "dim_products distinct sku_id":
            "SELECT COUNT(DISTINCT sku_id) FROM dim_products",

        "inventory product IDs":
            """
            SELECT DISTINCT sku_id FROM fact_daily_inventory ORDER BY sku_id
            LIMIT 30
            """,

        "dimension product IDs":
            """
            SELECT sku_id, product_name
            FROM dim_products
            ORDER BY sku_id
            LIMIT 30
            """,
    }

    for name, query in queries.items():
        print(f"\n--- {name} ---")
        result = c.execute(text(query))
        for row in result.fetchall():
            print(row)