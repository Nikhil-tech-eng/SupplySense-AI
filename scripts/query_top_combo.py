import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "supplysense_admin")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "secure_supplysense_pwd_2026")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5433")
DB_NAME = os.getenv("POSTGRES_DB", "supplysense")

engine = create_engine(f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

df = pd.read_sql('''SELECT p.category, w.region, COUNT(*) AS cnt
	FROM fact_daily_demand d JOIN dim_products p USING (sku_id)
	JOIN dim_warehouses w USING (warehouse_id)
	GROUP BY p.category, w.region ORDER BY cnt DESC LIMIT 5;''', engine)
print("Top 5 Combinations:")
print(df.to_string(index=False))

top_cat = df.iloc[0]['category']
top_reg = df.iloc[0]['region']
print(f"\nTop combination is: '{top_cat}' and '{top_reg}' with {df.iloc[0]['cnt']} rows")
