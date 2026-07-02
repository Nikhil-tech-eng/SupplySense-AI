import os
import json
import warnings


# ============================================================
# CONFIGURATION
# ============================================================

MAX_EPOCHS = 50

# MX330 has only 2 GB VRAM.
BATCH_SIZE = 8

LEARNING_RATE = 0.001

HIDDEN_SIZE = 32

ATTENTION_HEADS = 4

DROPOUT = 0.15

HIDDEN_CONTINUOUS_SIZE = 16

ENCODER_LENGTH = 30

PREDICTION_LENGTH = 7

QUANTILES = [
    0.1,
    0.5,
    0.9,
]


# ============================================================
# WARNINGS
# ============================================================

warnings.filterwarnings("ignore")


# ============================================================
# MAIN TRAINING
# ============================================================

def train_tft():

    print("\n")
    print("=" * 70)
    print("SUPPLYSENSE - TFT DEMAND FORECAST TRAINING")
    print("=" * 70)

    # --------------------------------------------------------
    # IMPORTANT
    #
    # Do NOT import torch / Lightning / PyTorch Forecasting
    # before the PostgreSQL data has been loaded.
    #
    # This avoids the confirmed Windows native crash caused
    # by importing torch before pandas.read_sql().
    # --------------------------------------------------------

    from tft_data_loader import (
        load_and_preprocess_data,
        get_dataloaders,
    )

    # ========================================================
    # 1. LOAD DATA
    # ========================================================

    print(
        "\n[1/6] "
        "Loading and preparing demand data..."
    )

    df = load_and_preprocess_data()

    series_count = (
        df.groupby(
            [
                "sku_id",
                "warehouse_id",
            ],
            observed=True,
        ).ngroups
    )

    print("\nDataset summary:")

    print(
        f"Rows      : "
        f"{len(df):,}"
    )

    print(
        f"Series    : "
        f"{series_count:,}"
    )

    print(
        f"Date range: "
        f"{df['date'].min().date()} "
        f"→ "
        f"{df['date'].max().date()}"
    )

    # ========================================================
    # NOW LOAD PYTORCH / LIGHTNING / PYTORCH FORECASTING
    # ========================================================

    import torch
    import mlflow

    from lightning.pytorch import Trainer

    from lightning.pytorch.callbacks import (
        EarlyStopping,
        ModelCheckpoint,
        LearningRateMonitor,
    )

    from pytorch_forecasting import (
        TemporalFusionTransformer,
    )

    from pytorch_forecasting.metrics import (
        QuantileLoss,
    )

    # ========================================================
    # GPU / CUDA CHECK
    # ========================================================

    print("\n")
    print("=" * 70)
    print("GPU / CUDA CHECK")
    print("=" * 70)

    if torch.cuda.is_available():

        device_name = (
            torch.cuda.get_device_name(0)
        )

        print(
            "CUDA available : True"
        )

        print(
            f"GPU            : "
            f"{device_name}"
        )

        print(
            f"CUDA version   : "
            f"{torch.version.cuda}"
        )

        try:

            total_memory = (
                torch.cuda
                .get_device_properties(0)
                .total_memory
                / 1024**3
            )

            print(
                f"GPU VRAM       : "
                f"{total_memory:.2f} GB"
            )

        except Exception:
            pass

        torch.cuda.empty_cache()

        accelerator = "gpu"

    else:

        print(
            "CUDA available : False"
        )

        print(
            "WARNING: Training will use CPU."
        )

        accelerator = "cpu"

    print("=" * 70)

    # ========================================================
    # 2. CREATE DATALOADERS
    # ========================================================

    print(
        "\n[2/6] "
        "Building TFT datasets..."
    )

    (
        training_dataset,
        validation_dataset,
        train_dataloader,
        val_dataloader,
    ) = get_dataloaders(
        df,
        batch_size=BATCH_SIZE,
    )

    # ========================================================
    # 3. DIRECTORIES
    # ========================================================

    os.makedirs(
        "models",
        exist_ok=True,
    )

    os.makedirs(
        "reports",
        exist_ok=True,
    )

    # ========================================================
    # 4. CALLBACKS
    # ========================================================

    early_stopping = (
        EarlyStopping(

            monitor="val_loss",

            min_delta=1e-4,

            patience=10,

            mode="min",

            verbose=True,
        )
    )

    checkpoint = (
        ModelCheckpoint(

            dirpath="models",

            filename="tft_best",

            monitor="val_loss",

            mode="min",

            save_top_k=1,
        )
    )

    # ========================================================
    # 5. CREATE TFT
    # ========================================================

    print(
        "\n[3/6] "
        "Creating TFT model..."
    )

    tft = (
        TemporalFusionTransformer
        .from_dataset(

            training_dataset,

            learning_rate=LEARNING_RATE,

            hidden_size=HIDDEN_SIZE,

            attention_head_size=(
                ATTENTION_HEADS
            ),

            dropout=DROPOUT,

            hidden_continuous_size=(
                HIDDEN_CONTINUOUS_SIZE
            ),

            loss=QuantileLoss(
                quantiles=QUANTILES
            ),

            optimizer="adam",

            reduce_on_plateau_patience=4,
        )
    )

    parameter_count = sum(
        p.numel()
        for p in tft.parameters()
        if p.requires_grad
    )

    print(
        f"Trainable parameters: "
        f"{parameter_count:,}"
    )

    # ========================================================
    # 6. MLFLOW
    # ========================================================

    print(
        "\n[4/6] "
        "Configuring MLflow..."
    )

    mlruns_path = (
        os.path.abspath(
            "mlruns"
        )
        .replace(
            "\\",
            "/",
        )
    )

    mlflow.set_tracking_uri(
        "sqlite:///mlflow.db"
    )
    
    mlflow.set_experiment(
        "Demand_Forecast_TFT"
    )

    # ========================================================
    # MLFLOW RUN
    # ========================================================

    with mlflow.start_run() as run:

        run_id = (
            run.info.run_id
        )

        print(
            f"MLflow Run: "
            f"{run_id}"
        )

        mlflow.log_params({

            "model": "TFT",

            "series_count":
                series_count,

            "encoder_length":
                ENCODER_LENGTH,

            "prediction_length":
                PREDICTION_LENGTH,

            "hidden_size":
                HIDDEN_SIZE,

            "attention_heads":
                ATTENTION_HEADS,

            "dropout":
                DROPOUT,

            "hidden_continuous_size":
                HIDDEN_CONTINUOUS_SIZE,

            "learning_rate":
                LEARNING_RATE,

            "batch_size":
                BATCH_SIZE,

            "max_epochs":
                MAX_EPOCHS,

            "quantiles":
                str(QUANTILES),

            "accelerator":
                accelerator,

            "gpu":
                (
                    torch.cuda.get_device_name(0)
                    if torch.cuda.is_available()
                    else "CPU"
                ),

            "target":
                "units_sold",

            "group_ids":
                "sku_id,warehouse_id",

            "features": (
                "calendar,"
                "promotion,"
                "holiday,"
                "product_attributes,"
                "warehouse_attributes,"
                "demand_lags,"
                "rolling_demand,"
                "weather,"
                "competitor_price,"
                "marketing,"
                "economic_index"
            ),
        })

        # ====================================================
        # TRAINER
        # ====================================================

        print(
            "\n[5/6] "
            "Configuring trainer..."
        )

        trainer = Trainer(

            max_epochs=MAX_EPOCHS,

            accelerator=accelerator,

            devices=1,

            gradient_clip_val=0.1,

            callbacks=[
                early_stopping,
                checkpoint,
            ],

            enable_progress_bar=True,

            enable_model_summary=True,

            logger=False,

            num_sanity_val_steps=0,
        )

        print(
            "\nStarting TFT training..."
        )

        print("-" * 70)

        print(
            f"Training device: "
            f"{accelerator}"
        )

        if torch.cuda.is_available():

            print(
                f"GPU: "
                f"{torch.cuda.get_device_name(0)}"
            )

        print(
            f"Batch size: "
            f"{BATCH_SIZE}"
        )

        print(
            f"Maximum epochs: "
            f"{MAX_EPOCHS}"
        )

        print("-" * 70)

        # ----------------------------------------------------
        # FIT
        # ----------------------------------------------------

        trainer.fit(

            tft,

            train_dataloaders=train_dataloader,

            val_dataloaders=val_dataloader,
        )

        # ====================================================
        # BEST CHECKPOINT
        # ====================================================

        best_checkpoint = (
            checkpoint.best_model_path
        )

        print("\n")
        print("=" * 70)
        print("TRAINING FINISHED")
        print("=" * 70)

        print(
            f"Best checkpoint:\n"
            f"{best_checkpoint}"
        )

        # ====================================================
        # LOAD BEST MODEL
        # ====================================================

        if (
            best_checkpoint
            and os.path.exists(
                best_checkpoint
            )
        ):

            print(
                "\nLoading best checkpoint..."
            )

            best_tft = (
                TemporalFusionTransformer
                .load_from_checkpoint(
                    best_checkpoint
                )
            )

        else:

            print(
                "\nBest checkpoint unavailable."
            )

            best_tft = tft

        best_tft.eval()

        # ====================================================
        # VALIDATION
        # ====================================================

        print(
            "\n[6/6] "
            "Evaluating TFT..."
        )

        raw_predictions = (
            best_tft.predict(

                val_dataloader,

                mode="raw",

                return_x=True,
            )
        )

        predictions = (
            raw_predictions
            .output
            .prediction
        )

        actuals = (
            raw_predictions
            .x["decoder_target"]
        )

        # ====================================================
        # P50 MEDIAN PREDICTION
        # ====================================================

        p50_prediction = (
            predictions[:, :, 1]
        )

        metrics = calculate_metrics(
            actuals,
            p50_prediction,
        )

        # ====================================================
        # RESULTS
        # ====================================================

        print("\n")
        print("=" * 70)
        print("TFT VALIDATION RESULTS")
        print("=" * 70)

        print(
            f"MAPE   : "
            f"{metrics['mape']:.2f}%"
        )

        print(
            f"MAE    : "
            f"{metrics['mae']:.2f}"
        )

        print(
            f"RMSE   : "
            f"{metrics['rmse']:.2f}"
        )

        print(
            f"WMAPE  : "
            f"{metrics['wmape']:.2f}%"
        )

        print(
            f"sMAPE  : "
            f"{metrics['smape']:.2f}%"
        )

        print("=" * 70)

        # ====================================================
        # SAVE METRICS
        # ====================================================

        metrics_output = {

            "model_type":
                "Temporal Fusion Transformer",

            "architecture":
                "TFT",

            "forecast_type":
                "Multi-horizon quantile",

            "target":
                "units_sold",

            "group_ids":
                [
                    "sku_id",
                    "warehouse_id",
                ],

            "series_count":
                series_count,

            "encoder_length":
                ENCODER_LENGTH,

            "prediction_length":
                PREDICTION_LENGTH,

            "quantiles":
                QUANTILES,

            "mape":
                round(
                    metrics["mape"],
                    4,
                ),

            "mae":
                round(
                    metrics["mae"],
                    4,
                ),

            "rmse":
                round(
                    metrics["rmse"],
                    4,
                ),

            "wmape":
                round(
                    metrics["wmape"],
                    4,
                ),

            "smape":
                round(
                    metrics["smape"],
                    4,
                ),

            "mlflow_run_id":
                run_id,

            "checkpoint":
                best_checkpoint,

            "device":
                (
                    torch.cuda.get_device_name(0)
                    if torch.cuda.is_available()
                    else "CPU"
                ),

            "batch_size":
                BATCH_SIZE,

            "max_epochs":
                MAX_EPOCHS,
        }

        metrics_file = (
            "models/tft_metrics.json"
        )

        with open(
            metrics_file,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                metrics_output,
                file,
                indent=4,
            )

        # ====================================================
        # MLFLOW METRICS
        # ====================================================

        mlflow.log_metrics({

            "mape":
                metrics["mape"],

            "mae":
                metrics["mae"],

            "rmse":
                metrics["rmse"],

            "wmape":
                metrics["wmape"],

            "smape":
                metrics["smape"],
        })

        print(
            f"\nMetrics saved to:"
            f"\n{metrics_file}"
        )

        print(
            "\nTFT training pipeline complete."
        )


# ============================================================
# METRICS
# ============================================================

def calculate_metrics(
    actuals,
    predictions,
):

    import torch

    actuals = (
        actuals
        .detach()
        .float()
    )

    predictions = (
        predictions
        .detach()
        .float()
    )

    errors = (
        actuals - predictions
    )

    # --------------------------------------------------------
    # MAE
    # --------------------------------------------------------

    mae = torch.mean(
        torch.abs(errors)
    )

    # --------------------------------------------------------
    # RMSE
    # --------------------------------------------------------

    rmse = torch.sqrt(
        torch.mean(
            errors ** 2
        )
    )

    # --------------------------------------------------------
    # MAPE
    # --------------------------------------------------------

    non_zero = (
        torch.abs(actuals) > 1e-6
    )

    if non_zero.any():

        mape = (
            torch.mean(
                torch.abs(
                    errors[non_zero]
                    / actuals[non_zero]
                )
            )
            * 100
        )

    else:

        mape = torch.tensor(
            0.0,
            device=actuals.device,
        )

    # --------------------------------------------------------
    # WMAPE
    # --------------------------------------------------------

    total_actual = torch.sum(
        torch.abs(actuals)
    )

    if total_actual > 1e-6:

        wmape = (
            torch.sum(
                torch.abs(errors)
            )
            / total_actual
        ) * 100

    else:

        wmape = torch.tensor(
            0.0,
            device=actuals.device,
        )

    # --------------------------------------------------------
    # sMAPE
    # --------------------------------------------------------

    denominator = (
        torch.abs(actuals)
        + torch.abs(predictions)
    )

    valid = (
        denominator > 1e-6
    )

    if valid.any():

        smape = (
            torch.mean(
                2
                * torch.abs(
                    errors[valid]
                )
                / denominator[valid]
            )
            * 100
        )

    else:

        smape = torch.tensor(
            0.0,
            device=actuals.device,
        )

    return {

        "mape":
            float(mape),

        "mae":
            float(mae),

        "rmse":
            float(rmse),

        "wmape":
            float(wmape),

        "smape":
            float(smape),
    }


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    train_tft()
