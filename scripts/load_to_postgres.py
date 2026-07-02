"""Guard against loading retired legacy data into PostgreSQL."""
raise SystemExit(
    "Legacy warehouse loader disabled. Use the validated PostgreSQL provisioning "
    "pipeline; no CSV/parquet data was read or modified."
)
