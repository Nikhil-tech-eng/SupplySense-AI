import os

import numpy as np
import pandas as pd

from sqlalchemy import create_engine


# ============================================================
# CONFIGURATION
# ============================================================

ENCODER_LENGTH = 30
PREDICTION_LENGTH = 7

# 8 GB RAM laptop
NUM_WORKERS = 0

# NVIDIA MX330 has 2 GB VRAM
DEFAULT_BATCH_SIZE = 8


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_database_url():
    """
    Get DATABASE_URL without depending on the backend package.

    Supports:
        postgresql+asyncpg://user:password@postgres:5432/database

    and converts it for the Windows-hosted synchronous
    Pandas/SQLAlchemy training process.
    """

    database_url = os.getenv("DATABASE_URL")

    if not database_url:

        current_dir = os.path.dirname(
            os.path.abspath(__file__)
        )

        project_root = os.path.dirname(current_dir)

        env_files = [
            os.path.join(project_root, ".env"),
            os.path.join(project_root, "backend", ".env"),
        ]

        for env_path in env_files:

            if not os.path.exists(env_path):
                continue

            try:

                with open(
                    env_path,
                    "r",
                    encoding="utf-8",
                ) as file:

                    for line in file:

                        line = line.strip()

                        if not line:
                            continue

                        if line.startswith("#"):
                            continue

                        if "=" not in line:
                            continue

                        key, value = line.split("=", 1)

                        key = key.strip()
                        value = value.strip()

                        if (
                            len(value) >= 2
                            and value[0] == value[-1]
                            and value[0] in ("'", '"')
                        ):
                            value = value[1:-1]

                        if key == "DATABASE_URL":

                            database_url = value
                            break

                if database_url:
                    break

            except OSError:
                continue

    if not database_url:

        raise ValueError(
            "\nDATABASE_URL is not configured.\n\n"
            "Set DATABASE_URL in the project .env file.\n"
        )

    database_url = database_url.strip()

    # --------------------------------------------------------
    # Convert async PostgreSQL driver to synchronous driver.
    # --------------------------------------------------------

    if database_url.startswith("postgresql+asyncpg://"):

        database_url = database_url.replace(
            "postgresql+asyncpg://",
            "postgresql+psycopg2://",
            1,
        )

    elif database_url.startswith("postgresql://"):

        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg2://",
            1,
        )

    # --------------------------------------------------------
    # Convert Docker hostname to Windows host.
    # --------------------------------------------------------

    if "@postgres:" in database_url:

        database_url = database_url.replace(
            "@postgres:",
            "@127.0.0.1:",
            1,
        )

    # --------------------------------------------------------
    # Docker PostgreSQL:
    #
    # Container port = 5432
    # Windows mapped port = 5433
    # --------------------------------------------------------

    if "@127.0.0.1:5432/" in database_url:

        database_url = database_url.replace(
            "@127.0.0.1:5432/",
            "@127.0.0.1:5433/",
            1,
        )

    return database_url


def get_database_engine():

    database_url = get_database_url()

    print("\nConnecting to PostgreSQL...")

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=1,
        max_overflow=0,
    )

    return engine


# ============================================================
# LOAD RAW DATABASE DATA
# ============================================================

def load_raw_data():

    engine = get_database_engine()

    query = """
        SELECT

            d.date,
            d.sku_id,
            d.warehouse_id,
            d.units_sold,
            d.demand_value,
            d.order_count,
            d.average_order_quantity,

            p.category,
            p.subcategory,
            p.abc_class,
            p.lifecycle_status,

            p.unit_cost,
            p.selling_price,
            p.unit_margin,
            p.margin_pct,
            p.unit_weight_kg,

            w.region,
            w.warehouse_type,
            w.storage_capacity_units,
            w.operating_days_per_week,

            f.promotion_flag,
            f.promotion_type,
            f.promotion_discount_pct,

            f.holiday_flag,
            f.holiday_name,

            f.temperature_c,
            f.precipitation_mm,
            f.weather_condition,

            f.competitor_price,
            f.competitor_price_index,

            f.marketing_spend,
            f.economic_index

        FROM fact_daily_demand d

        INNER JOIN dim_products p
            ON d.sku_id = p.sku_id

        INNER JOIN dim_warehouses w
            ON d.warehouse_id = w.warehouse_id

        LEFT JOIN fact_daily_features f
            ON d.date = f.date
            AND d.sku_id = f.sku_id
            AND d.warehouse_id = f.warehouse_id

        ORDER BY
            d.sku_id,
            d.warehouse_id,
            d.date
    """

    try:

        print("Executing demand query...")

        df = pd.read_sql(
            query,
            engine,
        )

    finally:

        engine.dispose()

    if df.empty:

        raise ValueError(
            "The demand query returned zero rows."
        )

    print(
        f"Raw database rows loaded: "
        f"{len(df):,}"
    )

    return df


# ============================================================
# LOAD AND PREPROCESS DATA
# ============================================================

def load_and_preprocess_data():

    # IMPORTANT:
    #
    # Do NOT import torch before this database read.
    #
    # The current Windows environment crashes with:
    #
    # torch imported
    #       +
    # pandas.read_sql()
    #
    # Therefore the database is deliberately loaded first.
    # PyTorch is imported only later inside get_dataloaders().
    #

    df = load_raw_data()

    # ========================================================
    # BASIC CLEANUP
    # ========================================================

    df["date"] = pd.to_datetime(
        df["date"]
    )

    df["sku_id"] = (
        df["sku_id"]
        .astype(str)
    )

    df["warehouse_id"] = (
        df["warehouse_id"]
        .astype(str)
    )

    # --------------------------------------------------------
    # Target
    # --------------------------------------------------------

    df["demand"] = pd.to_numeric(
        df["units_sold"],
        errors="coerce",
    ).fillna(0.0)

    # --------------------------------------------------------
    # Numeric database fields
    # --------------------------------------------------------

    numeric_columns = [

        "demand_value",
        "order_count",
        "average_order_quantity",

        "unit_cost",
        "selling_price",
        "unit_margin",
        "margin_pct",
        "unit_weight_kg",

        "storage_capacity_units",
        "operating_days_per_week",

        "promotion_discount_pct",

        "temperature_c",
        "precipitation_mm",

        "competitor_price",
        "competitor_price_index",

        "marketing_spend",
        "economic_index",
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    # --------------------------------------------------------
    # Categorical fields
    # --------------------------------------------------------

    categorical_columns = [

        "category",
        "subcategory",
        "abc_class",
        "lifecycle_status",

        "region",
        "warehouse_type",

        "promotion_type",
        "holiday_name",
        "weather_condition",
    ]

    for column in categorical_columns:

        df[column] = (
            df[column]
            .fillna("None")
            .astype(str)
        )

    # --------------------------------------------------------
    # Boolean fields
    # --------------------------------------------------------

    boolean_columns = [
        "promotion_flag",
        "holiday_flag",
    ]

    for column in boolean_columns:

        df[column] = (
            df[column]
            .fillna(False)
            .astype(int)
        )

    # ========================================================
    # ENSURE ONE ROW PER SERIES / DATE
    # ========================================================

    series_columns = [
        "sku_id",
        "warehouse_id",
    ]

    duplicate_count = int(
        df.duplicated(
            subset=[
                "date",
                "sku_id",
                "warehouse_id",
            ]
        ).sum()
    )

    if duplicate_count > 0:

        raise ValueError(
            "Duplicate rows detected at the expected "
            "date + sku_id + warehouse_id grain: "
            f"{duplicate_count:,}"
        )

    # ========================================================
    # VERIFY DAILY CONTINUITY
    #
    # Dataset is already generated at daily grain.
    # We verify continuity without expensive reindexing.
    # ========================================================

    print(
        "\nChecking daily time-series continuity..."
    )

    expected_start = df["date"].min()
    expected_end = df["date"].max()

    expected_days = (
        expected_end - expected_start
    ).days + 1

    series_count = (
        df.groupby(
            series_columns,
            observed=True,
        ).ngroups
    )

    expected_rows = (
        series_count * expected_days
    )

    if len(df) != expected_rows:

        raise ValueError(
            "Time-series continuity check failed.\n"
            f"Expected rows: {expected_rows:,}\n"
            f"Actual rows:   {len(df):,}\n"
        )

    # ========================================================
    # CALENDAR FEATURES
    # ========================================================

    df["day_of_week"] = (
        df["date"]
        .dt.dayofweek
        .astype(int)
    )

    df["month"] = (
        df["date"]
        .dt.month
        .astype(int)
    )

    df["day_of_month"] = (
        df["date"]
        .dt.day
        .astype(int)
    )

    df["week_of_year"] = (
        df["date"]
        .dt.isocalendar()
        .week
        .astype(int)
    )

    df["is_weekend"] = (
        df["day_of_week"] >= 5
    ).astype(int)

    # ========================================================
    # GLOBAL DAILY TIME INDEX
    # ========================================================

    global_start_date = df["date"].min()

    df["time_idx"] = (
        df["date"] - global_start_date
    ).dt.days.astype(int)

    # ========================================================
    # DEMAND HISTORY
    # ========================================================

    grouped = (
        df.groupby(
            series_columns,
            sort=False,
        )["demand"]
    )

    df["lag_1"] = grouped.shift(1)
    df["lag_7"] = grouped.shift(7)
    df["lag_14"] = grouped.shift(14)
    df["lag_28"] = grouped.shift(28)

    # ========================================================
    # ROLLING FEATURES
    # ========================================================

    df["rolling_mean_7"] = (
        grouped.transform(
            lambda x:
                x.shift(1)
                .rolling(
                    window=7,
                    min_periods=7,
                )
                .mean()
        )
    )

    df["rolling_mean_14"] = (
        grouped.transform(
            lambda x:
                x.shift(1)
                .rolling(
                    window=14,
                    min_periods=14,
                )
                .mean()
        )
    )

    df["rolling_mean_28"] = (
        grouped.transform(
            lambda x:
                x.shift(1)
                .rolling(
                    window=28,
                    min_periods=28,
                )
                .mean()
        )
    )

    df["rolling_std_7"] = (
        grouped.transform(
            lambda x:
                x.shift(1)
                .rolling(
                    window=7,
                    min_periods=7,
                )
                .std()
        )
    )

    df["rolling_std_28"] = (
        grouped.transform(
            lambda x:
                x.shift(1)
                .rolling(
                    window=28,
                    min_periods=28,
                )
                .std()
        )
    )

    # ========================================================
    # DEMAND TREND
    # ========================================================

    df["demand_trend"] = (
        df["rolling_mean_7"]
        - df["rolling_mean_28"]
    )

    # ========================================================
    # REMOVE INITIAL HISTORY PERIOD
    # ========================================================

    history_columns = [
        "lag_28",
        "rolling_mean_28",
        "rolling_std_28",
    ]

    df = (
        df
        .dropna(
            subset=history_columns
        )
        .reset_index(drop=True)
    )

    # ========================================================
    # CLEAN NUMERIC VALUES
    # ========================================================

    model_numeric_columns = [

        "demand",

        "demand_value",
        "order_count",
        "average_order_quantity",

        "unit_cost",
        "selling_price",
        "unit_margin",
        "margin_pct",
        "unit_weight_kg",

        "storage_capacity_units",
        "operating_days_per_week",

        "promotion_discount_pct",

        "temperature_c",
        "precipitation_mm",

        "competitor_price",
        "competitor_price_index",

        "marketing_spend",
        "economic_index",

        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",

        "rolling_mean_7",
        "rolling_mean_14",
        "rolling_mean_28",

        "rolling_std_7",
        "rolling_std_28",

        "demand_trend",
    ]

    for column in model_numeric_columns:

        df[column] = (
            pd.to_numeric(
                df[column],
                errors="coerce",
            )
            .replace(
                [np.inf, -np.inf],
                np.nan,
            )
            .fillna(0.0)
            .astype(np.float32)
        )

    # ========================================================
    # FINAL INTEGER TYPES
    # ========================================================

    integer_columns = [

        "time_idx",
        "day_of_week",
        "month",
        "day_of_month",
        "week_of_year",
        "is_weekend",

        "promotion_flag",
        "holiday_flag",
    ]

    for column in integer_columns:

        df[column] = (
            df[column]
            .fillna(0)
            .astype(int)
        )

    # ========================================================
    # FINAL CATEGORICAL TYPES
    # ========================================================

    final_categorical_columns = [

        "sku_id",
        "warehouse_id",

        "category",
        "subcategory",
        "abc_class",
        "lifecycle_status",

        "region",
        "warehouse_type",

        "promotion_type",
        "holiday_name",
        "weather_condition",
    ]

    for column in final_categorical_columns:

        df[column] = (
            df[column]
            .fillna("Unknown")
            .astype(str)
            .astype("category")
        )

    # ========================================================
    # DIAGNOSTICS
    # ========================================================

    series_count = (
        df.groupby(
            series_columns,
            observed=True,
        ).ngroups
    )

    print("\n")
    print("=" * 70)
    print("TFT DATASET PREPARED")
    print("=" * 70)

    print(
        f"Rows             : {len(df):,}"
    )

    print(
        f"Series           : {series_count:,}"
    )

    print(
        f"Date range       : "
        f"{df['date'].min().date()} "
        f"→ "
        f"{df['date'].max().date()}"
    )

    print(
        f"Memory usage     : "
        f"{df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
    )

    print(
        f"Demand total     : "
        f"{df['demand'].sum():,.0f}"
    )

    print("=" * 70)

    return df


# ============================================================
# CREATE TFT DATASETS AND DATALOADERS
# ============================================================

def get_dataloaders(
    df,
    batch_size=DEFAULT_BATCH_SIZE,
):

    # IMPORTANT:
    # PyTorch is imported HERE, only after the PostgreSQL
    # data has already been loaded and preprocessed.

    import torch

    from pytorch_forecasting import (
        TimeSeriesDataSet,
    )

    from pytorch_forecasting.data import (
        GroupNormalizer,
    )

    if df.empty:

        raise ValueError(
            "Cannot create TFT datasets from an empty DataFrame."
        )

    # ========================================================
    # CHRONOLOGICAL TRAIN / VALIDATION SPLIT
    # ========================================================

    unique_dates = (
        df["date"]
        .dt.normalize()
        .drop_duplicates()
        .sort_values()
        .to_numpy()
    )

    minimum_required_dates = (
        ENCODER_LENGTH
        + PREDICTION_LENGTH
        + 10
    )

    if len(unique_dates) < minimum_required_dates:

        raise ValueError(
            "Not enough dates to create "
            "training and validation sequences."
        )

    split_position = int(
        len(unique_dates) * 0.80
    )

    split_position = max(
        split_position,
        ENCODER_LENGTH + PREDICTION_LENGTH,
    )

    split_position = min(
        split_position,
        len(unique_dates) - PREDICTION_LENGTH,
    )

    training_cutoff_date = pd.Timestamp(
        unique_dates[
            split_position - 1
        ]
    )

    validation_start_date = pd.Timestamp(
        unique_dates[
            split_position
        ]
    )

    print("\n")
    print(
        "Training cutoff   :",
        training_cutoff_date.date(),
    )

    print(
        "Validation starts :",
        validation_start_date.date(),
    )

    # ========================================================
    # TFT FEATURE DEFINITIONS
    # ========================================================

    static_categoricals = [

        "category",
        "subcategory",
        "abc_class",
        "lifecycle_status",

        "region",
        "warehouse_type",
    ]

    static_reals = [

        "unit_cost",
        "selling_price",
        "unit_margin",
        "margin_pct",
        "unit_weight_kg",

        "storage_capacity_units",
        "operating_days_per_week",
    ]

    time_varying_known_categoricals = [

        "promotion_type",
        "holiday_name",
    ]

    time_varying_known_reals = [

        "time_idx",
        "day_of_week",
        "month",
        "day_of_month",
        "week_of_year",
        "is_weekend",

        "promotion_flag",
        "promotion_discount_pct",

        "holiday_flag",
    ]

    time_varying_unknown_reals = [

        "demand",
        "demand_value",
        "order_count",
        "average_order_quantity",

        "temperature_c",
        "precipitation_mm",

        "competitor_price",
        "competitor_price_index",

        "marketing_spend",
        "economic_index",

        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",

        "rolling_mean_7",
        "rolling_mean_14",
        "rolling_mean_28",

        "rolling_std_7",
        "rolling_std_28",

        "demand_trend",
    ]

    # ========================================================
    # TRAINING DATA
    # ========================================================

    training_df = (
        df[
            df["date"] <= training_cutoff_date
        ]
        .copy()
    )

    if training_df.empty:

        raise ValueError(
            "Training dataset is empty."
        )

    # ========================================================
    # TFT TRAINING DATASET
    # ========================================================

    training_dataset = TimeSeriesDataSet(

        training_df,

        time_idx="time_idx",

        target="demand",

        group_ids=[
            "sku_id",
            "warehouse_id",
        ],

        min_encoder_length=ENCODER_LENGTH,
        max_encoder_length=ENCODER_LENGTH,

        min_prediction_length=PREDICTION_LENGTH,
        max_prediction_length=PREDICTION_LENGTH,

        static_categoricals=static_categoricals,

        static_reals=static_reals,

        time_varying_known_categoricals=(
            time_varying_known_categoricals
        ),

        time_varying_known_reals=(
            time_varying_known_reals
        ),

        time_varying_unknown_reals=(
            time_varying_unknown_reals
        ),

        target_normalizer=GroupNormalizer(
            groups=[
                "sku_id",
                "warehouse_id",
            ],
            transformation="softplus",
        ),

        add_relative_time_idx=True,
        add_target_scales=True,
        add_encoder_length=True,

        allow_missing_timesteps=False,
    )

    # ========================================================
    # VALIDATION DATASET
    # ========================================================

    validation_time_idx = int(
        df.loc[
            df["date"] >= validation_start_date,
            "time_idx",
        ].min()
    )

    validation_dataset = (
        TimeSeriesDataSet.from_dataset(

            training_dataset,

            df.copy(),

            predict=False,

            stop_randomization=True,

            min_prediction_idx=validation_time_idx,
        )
    )

    # ========================================================
    # DATALOADERS
    # ========================================================

    use_pin_memory = (
        torch.cuda.is_available()
    )

    train_dataloader = (
        training_dataset.to_dataloader(

            train=True,

            batch_size=batch_size,

            num_workers=NUM_WORKERS,

            pin_memory=use_pin_memory,
        )
    )

    validation_dataloader = (
        validation_dataset.to_dataloader(

            train=False,

            batch_size=batch_size,

            num_workers=NUM_WORKERS,

            pin_memory=use_pin_memory,
        )
    )

    # ========================================================
    # DIAGNOSTICS
    # ========================================================

    print("\n")
    print("=" * 70)
    print("TFT DATALOADERS CREATED")
    print("=" * 70)

    print(
        f"Training samples   : "
        f"{len(training_dataset):,}"
    )

    print(
        f"Validation samples : "
        f"{len(validation_dataset):,}"
    )

    print(
        f"Batch size         : "
        f"{batch_size}"
    )

    print(
        f"DataLoader workers : "
        f"{NUM_WORKERS}"
    )

    print(
        f"Pin memory         : "
        f"{use_pin_memory}"
    )

    print("=" * 70)

    return (
        training_dataset,
        validation_dataset,
        train_dataloader,
        validation_dataloader,
    )

