# SupplySense

## A data-driven supply chain forecasting and operations intelligence platform

SupplySense is a research-oriented, full-stack supply chain project designed to evaluate how forecasting and operational analytics can support inventory planning, demand visibility, and procurement decision-making. The repository combines a FastAPI backend, a Next.js dashboard, and a validated PostgreSQL data model to explore the integration of machine learning with operational business intelligence.

The project is implemented as a practical prototype for supply chain analytics rather than a generic software template. It combines:

- a FastAPI service with route modules for dashboard, forecast, inventory, suppliers, market, procurement, logistics, weather, risk, and administrative views
- a Next.js frontend for operational monitoring and business-facing analytics
- a PostgreSQL-backed warehouse schema with authoritative tables such as `dim_products`, `dim_warehouses`, `dim_suppliers`, `fact_daily_demand`, `fact_daily_inventory`, `fact_daily_features`, and `fact_purchase_orders`
- LSTM and Temporal Fusion Transformer (TFT) forecasting workflows for demand prediction
- MLflow-based experiment tracking and model metadata exposure
- local development support using a Python virtual environment and Dockerized PostgreSQL

## Academic and applied focus

The repository emphasizes applied data science in a supply chain context. Its operational scope includes demand forecasting, warehouse monitoring, inventory health assessment, supplier risk evaluation, and procurement analytics. The implementation is anchored in structured relational data and uses model comparison as a decision-support mechanism rather than as a standalone black-box pipeline.

## Core capabilities

- baseline and advanced forecasting using LSTM and TFT model paths
- KPI-oriented dashboard views for supply chain performance monitoring
- inventory, warehouse, and demand analytics driven by validated warehouse tables
- supplier and procurement analytics for operational decision support
- weather and market impact views for contextual forecasting
- JWT-based authentication and role-based access control
- model comparison and inference endpoints for forecast evaluation
- local deployment workflow using PostgreSQL on port 5433 and a Next.js frontend on port 3000

## System architecture

```mermaid
flowchart LR
    User[User / Browser] --> Frontend[Next.js Frontend\nfrontend/]
    Frontend --> API[FastAPI API\nbackend/main.py]
    API --> PG[(PostgreSQL\nvalidated warehouse schema)]
    API --> ML[Forecasting Scripts\nml/train_lstm.py\nml/train_tft.py]
    ML --> Models[(Model artifacts\nmodels/)]
    ML --> MLflow[(MLflow tracking\nmlruns / mlflow.db)]
    Scripts[Data scripts / DB checks] --> PG
```

## Technology stack

| Layer | Technologies used in this repo |
| --- | --- |
| Backend | FastAPI, SQLAlchemy, Pydantic, JWT, Uvicorn |
| Frontend | Next.js 15, React 18, TypeScript, Tailwind CSS |
| Data / analytics | PostgreSQL, SQLAlchemy, Pandas, NumPy, scikit-learn |
| ML | PyTorch, PyTorch Forecasting, Lightning, LSTM, TFT |
| Tracking | MLflow |
| Auth | JWT + role checks in `backend/core/rbac.py` |
| Deployment support | Docker Compose, Dockerfiles under `infra/docker/` |


## Machine learning / forecasting architecture

### LSTM baseline

The repository contains an LSTM model implementation in `ml/lstm_model.py` and training logic in `ml/train_lstm.py`.

The training script:

- loads PostgreSQL data through `ml/data_loader.py`
- prepares sequences using a fixed lookback window
- scales features with `MinMaxScaler`
- trains a recurrent model with Adam optimizer and early stopping
- logs metrics to MLflow
- saves the best model as `models/lstm_best.pt`
- writes metrics to `models/lstm_metrics.json`

The current repository metrics are:

```json
{
  "test_mape": 13.983813285827637,
  "test_mae": 6.434107780456543,
  "test_rmse": 8.381196022033691,
  "trained_on": "single series",
  "model_type": "LSTM"
}
```

### TFT production model

The repository includes a TFT workflow in `ml/train_tft.py` and `ml/tft_data_loader.py`.

This path:

- loads a multiseries demand dataset from PostgreSQL
- builds temporal sequence datasets for TFT
- sets encoder length to 30 and prediction length to 7
- trains with Lightning and PyTorch Forecasting
- logs metrics to MLflow
- saves a checkpoint such as `models/tft-best.ckpt`

The repository metrics currently stored for TFT are:

```json
{
  "test_mape": 13.82465934753418,
  "test_mae": 6.577947616577148,
  "test_rmse": 8.630535125732422,
  "trained_on": "multi series",
  "model_type": "TFT"
}
```

### Training and inference workflow

1. PostgreSQL contains the validated warehouse and demand tables.
2. `ml/data_loader.py` and `ml/tft_data_loader.py` query the database and construct feature sets.
3. Training scripts produce model artifacts in `models/`.
4. `backend/routers/forecast.py` resolves model checkpoint paths and runs inference.
5. The frontend dashboard reads forecast endpoints such as `/api/forecast/model-comparison` and `/api/forecast/tft-predict`.


## Database architecture

This project is built around PostgreSQL as the authoritative operational database. The startup check in `backend/db.py` verifies required tables before the API starts:

- `dim_products`
- `dim_warehouses`
- `dim_suppliers`
- `bridge_supplier_sku`
- `fact_daily_demand`
- `fact_daily_inventory`
- `fact_daily_features`
- `fact_purchase_orders`

These tables are described in `backend/models/authoritative.py` and in `backend/SCHEMA_MIGRATION.md`.

### Important schema relationships

| Table | Role |
| --- | --- |
| `dim_products` | Product catalog, category, pricing, margins |
| `dim_warehouses` | Warehouse location and operating metadata |
| `dim_suppliers` | Supplier identity and reliability metrics |
| `bridge_supplier_sku` | Supplier-to-SKU cost and relationship data |
| `fact_daily_demand` | Daily demand and demand value |
| `fact_daily_inventory` | Inventory state and stockout status |
| `fact_daily_features` | Weather, promotion, holiday, market variables |
| `fact_purchase_orders` | Orders, delivery performance, on-time flags |

### Docker and PostgreSQL

`docker-compose.yml` currently defines one service:

This means the local stack starts a single PostgreSQL 16 instance on host port `5433`, not a full multi-container SaaS environment. The repo does not include a root-level database seed script that automatically populates the warehouse tables from CSVs or a dump on startup.

The code explicitly treats the warehouse schema as a provisioned, validated source and performs checks rather than creating the warehouse schema from scratch.

## Backend

The FastAPI application entry point is `backend/main.py`.

### Startup behavior

On application startup, `backend/main.py` loads environment variables from the project root `.env` and then calls `ensure_database_initialized()`. That check verifies the required PostgreSQL tables are available.

### Auth and RBAC

Authentication is implemented in:

- `backend/routers/auth.py`
- `backend/core/rbac.py`
- `backend/core/security.py`

The app supports a JWT flow and role checks for roles such as:

- `super_admin`
- `admin`
- `procurement_manager`
- `warehouse_manager`
- `forecast_analyst`
- `viewer`
- `auditor`

### Main API modules

| Route prefix | Purpose |
| --- | --- |
| `/api/auth` | Login, user management, JWT auth |
| `/api/dashboard` | KPIs and dashboard analytics |
| `/api/forecast` | Demand series, model comparison, LSTM/TFT predictions |
| `/api/inventory` | Inventory summary and stock analysis |
| `/api/suppliers` | Supplier score and risk views |
| `/api/market` | Commodity and market pricing |
| `/api/procurement` | Procurement cost and delivery analytics |
| `/api/logistics` | Shipping and regional performance |
| `/api/risk` | Risk overview and critical alerts |
| `/api/warehouse` | Warehouse occupancy and transfer suggestions |
| `/api/analytics` | Statistical and correlation views |
| `/api/weather` | Weather impact correlations |
| `/api/copilot` | Copilot AI interaction route |
| `/api/simulator` | Scenario simulation |
| `/api/explainability` | Model explainability and decision trace |
| `/api/mlops` | Experiment-run and model-registry metadata |
| `/api/decisions` | Decision log and summary |
| `/api/alerts` | Alert endpoints |
| `/api/admin` | System-health and admin information |

### Health endpoint

FastAPI exposes the app health endpoint at:

GET /api/health

It returns basic app metadata and a PostgreSQL connected state.

### Swagger / OpenAPI

If the backend is running, the default FastAPI documentation is available at:
http://127.0.0.1:8000/docs

## Frontend

The frontend lives in `frontend/` and uses Next.js with React and TypeScript.

Key app files:

- `frontend/src/app/layout.tsx`
- `frontend/src/app/(dashboard)/page.tsx`
- `frontend/src/lib/api/client.ts`
- `frontend/src/components/maps/SupplyChainMap.tsx`

The dashboard pages appear to cover the following operational areas:

- admin
- alerts
- analytics
- copilot
- decisions
- explainability
- forecast
- inventory
- logistics
- market
- mlops
- procurement
- risk
- simulator
- suppliers
- users
- warehouse
- weather

## Data pipeline

The current repository follows a clear operational data path:

CSV / source datasets
    ↓
feature engineering and SQL preparation scripts
    ↓
PostgreSQL authoritative warehouse tables
    ↓
FastAPI API queries and dashboard endpoints
    ↓
Next.js frontend visualizations and forecasting pages

Examples from the repo include:

- `scripts/clean_data.py`
- `scripts/feature_engineering.py`
- `scripts/load_to_postgres.py`
- `scripts/setup_postgres_schema.py`
- `ml/data_loader.py`
- `ml/tft_data_loader.py`


## Installation prerequisites

- Python 3.11+
- Node.js 20+
- pnpm 9+
- PostgreSQL 16 (Dockerized via Compose is supported)
- Docker Desktop or Docker Engine for local PostgreSQL support
- Git

## Environment variable setup

Use the repository examples as templates and do not commit real credentials.

### Root environment example

Copy `.env.example` to `.env` and adjust values.

Never expose real JWT secrets, database credentials, API keys, or passwords in documentation, screenshots, or commit history.

## Docker setup

### Start PostgreSQL

From the project root:
docker compose up -d postgres

or the legacy Compose equivalent:
docker-compose up -d postgres

This starts PostgreSQL on:

- host port: `5433`
- container port: `5432`
- database: `supplysense`
- user: `supplysense_admin`

### Important note about database initialization

The repository does not currently include a startup pipeline that automatically restores a SQL dump or seeds the warehouse schema from CSVs inside `docker-compose.yml`.

According to the code:

- `backend/db.py` verifies that the authoritative tables already exist
- `scripts/setup_postgres_schema.py` verifies schema presence without changing it
- `scripts/load_to_postgres.py` exits with a message indicating legacy loading is disabled
- `backend/SCHEMA_MIGRATION.md` describes the schema as a validated, authoritative warehouse dataset

This means the expected flow is: provision PostgreSQL externally or locally, ensure the authoritative tables exist, and then run the app.

## Database initialization

The repository contains validation and schema-check scripts, not a full ORM migration bootstrap for the authoritative warehouse tables.

If the database is not already populated, create or restore the required warehouse data before starting the app.

## Backend startup commands

Start the backend from the project root with the virtual environment activated:

uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

## Frontend startup commands

From the project root:


cd frontend
pnpm install
pnpm dev

The default frontend URL is:
http://127.0.0.1:3000


## ML inference and forecasting commands

The project includes forecasting endpoints and direct validation scripts. Examples:

```bash
python scripts/verify_tft_endpoint.py
python scripts/test_complete_tft.py
python scripts/test_tft_direct.py
```

The API endpoint used by the dashboard is:

```text
GET /api/forecast/tft-predict
```

Forecast route parameters include:

- `category`
- `region`
- `sku_id`
- `warehouse_id`
- `model` (`tft` or `lstm`)

## Testing instructions

The project includes a small, focused test suite under `tests/`.

Run:
pytest tests/test_forecast_inference.py

The repository test file checks:
- model comparison output shape
- forecast endpoint contract for 7-day predictions
- TFT categorical coercion behavior

## Model performance results

The repository currently stores the following metrics in `models/lstm_metrics.json` and `models/tft_metrics.json`:

| Model | MAPE   | MAE  | RMSE | Source                     |
| ---   | ---    | ---  | ---  | ---                        |
| LSTM  | 13.98% | 6.43 | 8.38 | `models/lstm_metrics.json` |
| TFT   | 13.82% | 6.58 | 8.63 | `models/tft_metrics.json`  |

The backend model comparison endpoint returns a recommended model based on current metric values. At the time of this repo state, the TFT model has the lower MAPE and is therefore selected by `backend/routers/forecast.py` when both sets of metrics are present.

## Security notes

- Keep `.env` and `.env.local` files local and uncommitted.
- Do not commit API keys or JWT secrets.
- `backend/core/rbac.py` uses JWT-based authorization.
- `scripts/seed_auth.py` writes demo users with a seeded password; use it only for local dev/testing scenarios.
- The app is not presented as production-hardened infrastructure in this repository.

## Troubleshooting

### PostgreSQL connection issues

- Confirm Docker is running and the service is listening on port 5433.
- Check that `POSTGRES_HOST`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` match the database you started.
- The code uses `127.0.0.1:5433` by default for local host access in the validated schema flow.

### Missing tables on startup

If the API logs a missing-table error, verify:

```bash
python scripts/check_schema.py
```

The application is designed to verify required tables rather than create them automatically.

### Frontend cannot reach backend

- Confirm `NEXT_PUBLIC_API_URL` is set correctly in `frontend/.env.local`
- Ensure the FastAPI service is running on `127.0.0.1:8000`
- Check the browser dev console and the backend logs for 404 or 500 responses

### Model inference fails

- Make sure the model artifact exists in `models/` or `ml_improved/`
- Confirm the checkpoint path matches the one expected by `backend/routers/forecast.py`
- Use the training scripts to regenerate the model files if necessary

## Development workflow

A typical local workflow is:

1. Create and activate a Python environment
2. Install repo dependencies
3. Start PostgreSQL with Docker
4. Ensure the validated warehouse schema is present
5. Start the backend with Uvicorn
6. Start the frontend with pnpm
7. Run model training or inference scripts as needed
8. Validate API flows through `/docs` or pytest

## Future improvements

The following are clearly planned ideas rather than confirmed current capabilities:

- deeper warehouse and procurement automation
- more advanced multi-model ensembling and auto-retraining pipelines
- tighter integration with Kafka, Airflow, and event-driven orchestration
- broader authentication and multi-tenant hardening
- production-ready deployment packaging and cloud infrastructure automation

## License

This project is distributed under the terms of the repository license.

See [LICENSE](LICENSE) for details.

## Contributors / authorship

## Author
**Nikhil Teckchandani**
Sole Developer & Project Author
* GitHub : https://github.com/Nikhil-tech-eng
* Mail id: teckchandaninikhil@gmail.com

