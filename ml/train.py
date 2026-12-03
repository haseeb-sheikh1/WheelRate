"""Train and evaluate Multiple Linear Regression (Lab 06 style) on the full CSV.

Follows CS-3105 Lab 05 & Lab 06 step by step:
  1. Load pakistan_used_cars_clean.csv and verify ref_year (Year + Age == 2020)
  2. Split 80/20 (random_state=42) before computing imputation medians
  3. Build Age, KM_k, KMs_missing + one-hot columns via pd.get_dummies(drop_first=True)
  4. Fit Simple LinearRegression (Age only) vs Multiple LinearRegression (all features)
  5. Save model artifact (car_price_model.joblib) and CSV metadata (ui_options.json)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.features import build_model_matrix

CSV_PATH = PROJECT_ROOT / "data" / "pakistan_used_cars_clean.csv"
ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "car_price_model.joblib"
OPTIONS_PATH = ARTIFACTS_DIR / "ui_options.json"

SIMPLE_MODEL_NAME = "Simple LinearRegression (Age only, Lab 05)"
MULTIPLE_MODEL_NAME = "Multiple LinearRegression (All features, Lab 06)"


def load_full_data(csv_path: Path) -> tuple[pd.DataFrame, int, dict[str, int]]:
    """Step 1: Load all CSV rows and verify the dataset's fixed reference year."""
    df = pd.read_csv(csv_path)
    ref_years = (df["Year"] + df["Age"]).unique()
    if len(ref_years) != 1:
        raise ValueError(f"Expected single reference year, found: {ref_years}")

    stats = {
        "raw_rows": len(df),
        "clean_rows": len(df),
        "missing_kms_rows": int(df["KMs Driven"].isna().sum()),
    }
    return df, int(ref_years[0]), stats


def compute_km_medians(train_df: pd.DataFrame, full_df: pd.DataFrame) -> dict[str, object]:
    """Step 2: Compute training-set KM medians (no leakage) and exact CSV KM bounds."""
    by_cond_year = (
        train_df.groupby(["Condition", "Year"])["KMs Driven"]
        .median()
        .dropna()
        .to_dict()
    )
    by_cond = train_df.groupby("Condition")["KMs Driven"].median().dropna().to_dict()
    return {
        "by_cond_year": {(str(k[0]), int(k[1])): float(v) for k, v in by_cond_year.items()},
        "by_cond": {str(k): float(v) for k, v in by_cond.items()},
        "global": float(train_df["KMs Driven"].median()),
        "km_min": float(full_df["KMs Driven"].min()),
        "km_max": float(full_df["KMs Driven"].max()),
    }


def evaluate_predictions(y_true: pd.Series, pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R2, and non-positive prediction count."""
    return {
        "mae_lakh": round(float(mean_absolute_error(y_true, pred)), 3),
        "rmse_lakh": round(float(mean_squared_error(y_true, pred) ** 0.5), 3),
        "r2": round(float(r2_score(y_true, pred)), 4),
        "negative_preds": int((pred <= 0).sum()),
    }


def train_and_evaluate(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
) -> tuple[LinearRegression, LinearRegression, dict[str, float], dict[str, float], list[dict[str, Any]]]:
    """Step 4: Fit Simple (Age only) and Multiple (all features) LinearRegression."""
    simple_lr = LinearRegression().fit(X_train[["Age"]], y_train)
    m_simple = evaluate_predictions(y_test, simple_lr.predict(X_test[["Age"]]))

    full_lr = LinearRegression().fit(X_train, y_train)
    m_full = evaluate_predictions(y_test, full_lr.predict(X_test))

    comparison = [
        {"model": SIMPLE_MODEL_NAME, "num_features": 1, **m_simple},
        {"model": MULTIPLE_MODEL_NAME, "num_features": X_train.shape[1], **m_full},
    ]
    return full_lr, simple_lr, m_full, m_simple, comparison


def build_ui_options(
    df: pd.DataFrame,
    ref_year: int,
    data_stats: dict[str, int],
    model_comparison: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build dropdown options, numeric bounds, and mode/median defaults strictly from CSV."""
    brand_models = {
        str(brand): sorted(grp["Model"].dropna().unique().tolist())
        for brand, grp in df.groupby("Brand")
    }
    model_stats = {
        f"{brand}||{model}": {
            "count": int(len(grp)),
            "median_lakh": round(float(grp["Price_lakh"].median()), 2),
            "min_year": int(grp["Year"].min()),
            "max_year": int(grp["Year"].max()),
            "fuels": grp["Fuel"].value_counts().index.tolist(),
            "conditions": grp["Condition"].value_counts().index.tolist(),
            "transaction_types": grp["Transaction Type"].value_counts().index.tolist(),
            "registered_cities": grp["Registered City"].value_counts().index.tolist(),
            "km_min": int(grp["KMs Driven"].min()) if grp["KMs Driven"].notna().any() else int(df["KMs Driven"].min()),
            "km_max": int(grp["KMs Driven"].max()) if grp["KMs Driven"].notna().any() else int(df["KMs Driven"].max()),
            "default_fuel": str(grp["Fuel"].mode().iloc[0]),
            "default_condition": str(grp["Condition"].mode().iloc[0]),
            "default_transaction_type": str(grp["Transaction Type"].mode().iloc[0]),
            "default_registered_city": str(grp["Registered City"].mode().iloc[0]),
            "default_year": int(grp["Year"].median()),
            "default_kms_driven": int(grp["KMs Driven"].median()) if grp["KMs Driven"].notna().any() else int(df["KMs Driven"].median()),
        }
        for (brand, model), grp in df.groupby(["Brand", "Model"])
    }

    return {
        "ref_year": ref_year,
        "year_min": int(df["Year"].min()),
        "year_max": int(df["Year"].max()),
        "km_min": int(df["KMs Driven"].min()),
        "km_max": int(df["KMs Driven"].max()),
        "defaults": {
            "fuel": str(df["Fuel"].mode().iloc[0]),
            "condition": str(df["Condition"].mode().iloc[0]),
            "transaction_type": str(df["Transaction Type"].mode().iloc[0]),
            "registered_city": str(df["Registered City"].mode().iloc[0]),
            "year": int(df["Year"].median()),
            "kms_driven": int(df["KMs Driven"].median()),
        },
        "brands": sorted(df["Brand"].dropna().unique().tolist()),
        "brand_models": brand_models,
        "fuels": df["Fuel"].value_counts().index.tolist(),
        "conditions": df["Condition"].value_counts().index.tolist(),
        "transaction_types": df["Transaction Type"].value_counts().index.tolist(),
        "registered_cities": df["Registered City"].value_counts().index.tolist(),
        "model_stats": model_stats,
        "data_stats": data_stats,
        "selected_model": MULTIPLE_MODEL_NAME,
        "model_comparison": model_comparison,
    }


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df, ref_year, data_stats = load_full_data(CSV_PATH)
    print("Full CSV summary:", data_stats)

    train_raw, test_raw = train_test_split(df, test_size=0.2, random_state=42)
    km_medians = compute_km_medians(train_raw, df)

    X_train = build_model_matrix(train_raw, ref_year=ref_year, km_medians=km_medians)
    feature_columns = list(X_train.columns)
    X_test = build_model_matrix(
        test_raw, ref_year=ref_year, km_medians=km_medians, feature_columns=feature_columns
    )
    print(f"Train shape: {X_train.shape} | Test shape: {X_test.shape}")

    full_lr, simple_lr, m_full, m_simple, comparison = train_and_evaluate(
        X_train, X_test, train_raw["Price_lakh"], test_raw["Price_lakh"]
    )
    print("\nTest Set Comparison (Lab 06 Task 6 style):")
    print(pd.DataFrame(comparison).to_string(index=False))

    coefs = pd.Series(full_lr.coef_, index=feature_columns)
    print(f"\nIntercept (b0): {full_lr.intercept_:.4f}")
    print(f"b_Age: {coefs['Age']:.4f} | b_KM_k: {coefs['KM_k']:.4f} | b_KMs_missing: {coefs['KMs_missing']:.4f}")

    ui_options = build_ui_options(df, ref_year, data_stats, comparison)
    artifact = {
        "best_model": full_lr,
        "best_model_name": MULTIPLE_MODEL_NAME,
        "best_metrics": m_full,
        "baseline_model": simple_lr,
        "baseline_model_name": SIMPLE_MODEL_NAME,
        "baseline_metrics": m_simple,
        "feature_columns": feature_columns,
        "ref_year": ref_year,
        "km_medians": km_medians,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "data_stats": data_stats,
        "model_comparison": comparison,
    }

    joblib.dump(artifact, MODEL_PATH, compress=3)
    OPTIONS_PATH.write_text(json.dumps(ui_options, indent=2), encoding="utf-8")
    print(f"\nSaved model artifact: {MODEL_PATH} ({MODEL_PATH.stat().st_size / 1024:.1f} KB)")
    print(f"Saved UI options:     {OPTIONS_PATH} ({OPTIONS_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
