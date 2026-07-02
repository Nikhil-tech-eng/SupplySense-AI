"""
backend/routers/mlops.py
MLOps Center — real MLflow runs + real model metadata + real pipeline status.
"""

import os
import json
from datetime import datetime
from fastapi import APIRouter

router = APIRouter()

BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

MLRUNS_PATH = os.path.join(BASE_DIR, "mlruns")
MODELS_DIR = os.path.join(BASE_DIR, "ml_improved")
METRICS_DIR = os.path.join(BASE_DIR, "models")


# ============================================================
# HELPERS
# ============================================================

def _read_json(path):
    if not os.path.exists(path):
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _file_info(path):
    if not os.path.exists(path):
        return None

    stat = os.stat(path)

    return {
        "size_mb": round(stat.st_size / 1024 / 1024, 3),
        "last_modified": datetime.fromtimestamp(
            stat.st_mtime
        ).isoformat()
    }


def _model_info(
    name,
    version,
    architecture,
    filename,
    metrics_filename
):
    model_path = os.path.join(MODELS_DIR, filename)
    metrics_path = os.path.join(METRICS_DIR, metrics_filename)

    if not os.path.exists(model_path):
        return None

    info = _file_info(model_path)
    metrics = _read_json(metrics_path)

    return {
        "name": name,
        "version": version,
        "stage": "Production",
        "file": f"models/{filename}",
        "file_size_mb": info["size_mb"],
        "last_modified": info["last_modified"],
        "architecture": architecture,
        "metrics": metrics,
        "metrics_file": f"models/{metrics_filename}",
    }


# ============================================================
# EXPERIMENT RUNS
# ============================================================

TRAINING_HISTORY = os.path.join(
    MODELS_DIR,
    "training_history.json"
)

@router.get("/experiment-runs")
def experiment_runs():

    if not os.path.exists(TRAINING_HISTORY):
        return {
            "runs": [],
            "total_runs": 0,
            "source": "Google Colab",
            "tracking_type": "Training History",
            "note": "No training history found."
        }

    history = _read_json(TRAINING_HISTORY)

    runs = history.get("runs", [])

    return {
        "runs": runs,
        "total_runs": len(runs),
        "source": "Google Colab",
        "tracking_type": "Training History",
        "note": "Historical training results from Google Colab."
    }

    


# ============================================================
# MODEL REGISTRY
# ============================================================

@router.get("/model-registry")
def model_registry():

    models = []

    # --------------------------------------------------------
    # LSTM
    # --------------------------------------------------------

    lstm = _model_info(
        name="LSTM Demand Forecaster",
        version="1.0",
        architecture="LSTM",
        filename="lstm_best.pt",
        metrics_filename="lstm_metrics.json"
    )

    if lstm:
        models.append(lstm)

    # --------------------------------------------------------
    # TFT
    # --------------------------------------------------------

    tft = _model_info(
        name="TFT Demand Forecaster",
        version="1.0",
        architecture="Temporal Fusion Transformer",
        filename="tft-best.ckpt",
        metrics_filename="tft_metrics.json"
    )

    if tft:
        models.append(tft)

    return {
        "models": models,
        "total": len(models),
        "models_directory": "models/",
        "note": "Only physically existing trained model files are shown."
    }


# ============================================================
# PIPELINE DAG STATUS
# ============================================================

@router.get("/dag-status")
def dag_status():

    steps = [
        {
            "name": "Data Ingestion",
            "paths": [
                "datasets/raw"
            ]
        },
        {
            "name": "Data Processing",
            "paths": [
                "datasets/processed"
            ]
        },
        {
            "name": "Feature Engineering",
            "paths": [
                "ml/data_loader.py"
            ]
        },
        {
            "name": "LSTM Training",
            "paths": [
                "ml_improved/lstm_best.pt"
            ]
        },
        {
            "name": "TFT Training",
            "paths": [
                "ml_improved/tft-best.ckpt"
            ]
        },
        {
            "name": "Metrics Logging",
            "paths": [
                "models/lstm_metrics.json",
                "models/tft_metrics.json"
            ]
        },
        {
            "name": "Market Scheduler",
            "paths": [
                "datasets/processed/live_prices.json"
            ]
        },
        {
            "name": "Alert System",
            "paths": [
                "scripts/email_alerter.py"
            ]
        },
        {
            "name": "API Backend",
            "paths": [
                "backend/main.py"
            ]
        }
    ]

    result = []

    for step in steps:

        exists = True
        latest_modified = None

        for relative_path in step["paths"]:

            path = os.path.join(
                BASE_DIR,
                relative_path
            )

            if not os.path.exists(path):
                exists = False
                continue

            stat = os.stat(path)

            modified = stat.st_mtime

            if latest_modified is None or modified > latest_modified:
                latest_modified = modified

        result.append({
            "name": step["name"],
            "status": "success" if exists else "pending",
            "exists": exists,
            "last_modified":
                datetime.fromtimestamp(
                    latest_modified
                ).isoformat()
                if latest_modified
                else None
        })

    return result