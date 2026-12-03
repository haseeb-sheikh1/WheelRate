"""FastAPI backend serving WheelRate Multiple LinearRegression predictions and static UI."""

from __future__ import annotations

import json
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.schemas import MarketStats, PredictRequest, PredictResponse
from ml.features import build_model_matrix

logger = logging.getLogger("wheelrate.api")

MODEL_PATH = PROJECT_ROOT / "ml" / "artifacts" / "car_price_model.joblib"
OPTIONS_PATH = PROJECT_ROOT / "ml" / "artifacts" / "ui_options.json"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
MIN_DISPLAY_LAKH = 0.5

STATE: dict[str, Any] = {}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Load trained joblib artifact and UI options once on server startup."""
    if not MODEL_PATH.exists() or not OPTIONS_PATH.exists():
        raise RuntimeError(
            "Model artifacts not found. Run `python ml/train.py` before starting the API."
        )
    STATE["artifact"] = joblib.load(MODEL_PATH)
    STATE["options"] = json.loads(OPTIONS_PATH.read_text(encoding="utf-8"))
    logger.info("Loaded WheelRate model (%s)", STATE["artifact"]["best_model_name"])
    yield
    STATE.clear()


app = FastAPI(
    title="WheelRate — Used Car Price Prediction API",
    description="Scales CS-3105 Lab 05/06 Multiple LinearRegression on OLX Pakistan car ads into a REST API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_frontend_no_cache_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path in {"/", "/index.html", "/app.js", "/styles.css"}:
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    return response


def _validate_request(req: PredictRequest, options: dict[str, Any]) -> None:
    """Validate category values and Brand -> Model pairing against CSV options."""
    valid_models = options["brand_models"].get(req.brand)
    if valid_models is None:
        raise HTTPException(status_code=422, detail=f"Unknown brand: {req.brand}")
    if req.model not in valid_models:
        raise HTTPException(
            status_code=422,
            detail=f"Model '{req.model}' does not belong to brand '{req.brand}'.",
        )

    stats = options.get("model_stats", {}).get(f"{req.brand}||{req.model}")
    if stats and req.year < int(stats["min_year"]):
        raise HTTPException(
            status_code=422,
            detail=f"Minimum model year for '{req.brand} {req.model}' in CSV is {stats['min_year']}.",
        )
    if stats and req.year > int(stats["max_year"]):
        raise HTTPException(status_code=422, detail=f"Maximum model year for '{req.brand} {req.model}' in CSV is {stats['max_year']}.")

    category_checks = [
        (req.fuel, "fuels", "fuel type"),
        (req.condition, "conditions", "condition"),
        (req.transaction_type, "transaction_types", "transaction type"),
        (req.registered_city, "registered_cities", "registered city"),
    ]
    for value, option_key, label in category_checks:
        allowed = stats.get(option_key, options[option_key]) if stats else options[option_key]
        if value not in allowed:
            raise HTTPException(status_code=422, detail=f"Unknown {label}: {value}")


def _request_to_dataframe(req: PredictRequest) -> pd.DataFrame:
    """Convert validated Pydantic input into a 1-row DataFrame matching CSV column names."""
    return pd.DataFrame(
        [
            {
                "Brand": req.brand,
                "Model": req.model,
                "Fuel": req.fuel,
                "Condition": req.condition,
                "Transaction Type": req.transaction_type,
                "Registered City": req.registered_city,
                "Year": req.year,
                "KMs Driven": np.nan if req.kms_driven is None else float(req.kms_driven),
            }
        ]
    )


@app.get("/health")
def health() -> dict[str, Any]:
    artifact = STATE["artifact"]
    return {
        "status": "ok",
        "ref_year": artifact["ref_year"],
        "train_rows": artifact["train_rows"],
        "test_rows": artifact["test_rows"],
        "feature_count": len(artifact["feature_columns"]),
        "best_model_name": artifact["best_model_name"],
        "best_metrics": artifact["best_metrics"],
        "baseline_model_name": artifact["baseline_model_name"],
        "baseline_metrics": artifact["baseline_metrics"],
        "data_stats": artifact["data_stats"],
        "model_comparison": artifact["model_comparison"],
    }


@app.get("/options")
def get_options() -> dict[str, Any]:
    return STATE["options"]


@app.post("/predict", response_model=PredictResponse)
def predict_price(req: PredictRequest) -> PredictResponse:
    artifact = STATE["artifact"]
    options = STATE["options"]
    _validate_request(req, options)

    ref_year = int(artifact["ref_year"])
    feature_columns: list[str] = artifact["feature_columns"]
    X_row = build_model_matrix(
        _request_to_dataframe(req),
        ref_year=ref_year,
        km_medians=artifact["km_medians"],
        feature_columns=feature_columns,
    )

    full_lr = artifact["best_model"]
    simple_lr = artifact["baseline_model"]

    raw_pred = float(full_lr.predict(X_row)[0])
    pred_lakh = max(raw_pred, MIN_DISPLAY_LAKH)
    simple_pred = max(float(simple_lr.predict(X_row[["Age"]])[0]), MIN_DISPLAY_LAKH)

    mae = float(artifact["best_metrics"]["mae_lakh"])
    low_lakh = max(MIN_DISPLAY_LAKH, round(pred_lakh - mae, 2))
    high_lakh = round(pred_lakh + mae, 2)

    age_idx = feature_columns.index("Age")
    km_idx = feature_columns.index("KM_k")
    stats_raw = options["model_stats"].get(f"{req.brand}||{req.model}")

    return PredictResponse(
        predicted_price_lakh=round(pred_lakh, 2),
        raw_linear_price_lakh=round(raw_pred, 2),
        predicted_price_pkr=int(round(round(pred_lakh, 2) * 100_000)),
        range_low_lakh=low_lakh,
        range_high_lakh=high_lakh,
        baseline_linear_price_lakh=round(simple_pred, 2),
        age_used=int(X_row["Age"].iloc[0]),
        km_k_used=round(float(X_row["KM_k"].iloc[0]), 1),
        kms_imputed=bool(int(X_row["KMs_missing"].iloc[0])),
        ref_year=ref_year,
        intercept_b0=round(float(full_lr.intercept_), 4),
        coef_age=round(float(full_lr.coef_[age_idx]), 4),
        coef_km_k=round(float(full_lr.coef_[km_idx]), 4),
        model_name=artifact["best_model_name"],
        baseline_model_name=artifact["baseline_model_name"],
        market_stats=MarketStats(**stats_raw) if stats_raw else None,
    )


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
