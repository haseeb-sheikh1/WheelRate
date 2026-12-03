"""Shared Lab-06 feature engineering used by both training and live API inference."""

from __future__ import annotations

import pandas as pd

NUM_COLS = ["Age", "KM_k", "KMs_missing"]
CAT_COLS = [
    "Brand",
    "Model",
    "Fuel",
    "Condition",
    "Transaction Type",
    "Registered City",
]


def _impute_kms_vectorized(df: pd.DataFrame, km_medians: dict[str, object]) -> pd.Series:
    """Fill missing KMs Driven using vectorized lookups: (Condition, Year) -> Condition -> global."""
    by_cond_year: dict[tuple[str, int], float] = km_medians["by_cond_year"]  # type: ignore[assignment]
    by_cond: dict[str, float] = km_medians["by_cond"]  # type: ignore[assignment]
    global_med: float = float(km_medians["global"])  # type: ignore[arg-type]

    cond_year_keys = pd.MultiIndex.from_arrays(
        [df["Condition"].astype(str), df["Year"].astype(int)]
    )
    fallback_cond_year = pd.Series(cond_year_keys.map(by_cond_year), index=df.index, dtype="float64")
    fallback_cond = df["Condition"].astype(str).map(by_cond).astype("float64")

    kms = (
        df["KMs Driven"]
        .astype("float64")
        .fillna(fallback_cond_year)
        .fillna(fallback_cond)
        .fillna(global_med)
    )
    km_min = float(km_medians.get("km_min", 0.0))  # type: ignore[arg-type]
    km_max = float(km_medians.get("km_max", 1_000_000.0))  # type: ignore[arg-type]
    return kms.clip(km_min, km_max)


def prepare_features_df(
    df: pd.DataFrame,
    ref_year: int,
    km_medians: dict[str, object],
) -> pd.DataFrame:
    """Build Lab-06 numeric columns (Age, KM_k, KMs_missing) + categorical columns."""
    out = df.copy()
    out["Age"] = (ref_year - out["Year"]).clip(lower=0)
    out["KMs_missing"] = out["KMs Driven"].isna().astype(int)
    out["KM_k"] = _impute_kms_vectorized(out, km_medians) / 1000.0
    return out[NUM_COLS + CAT_COLS]


def build_model_matrix(
    raw_df: pd.DataFrame,
    ref_year: int,
    km_medians: dict[str, object],
    feature_columns: list[str] | None = None,
) -> pd.DataFrame:
    """One-hot encode categories (drop_first=True for training, reindex for inference)."""
    feat_df = prepare_features_df(raw_df, ref_year=ref_year, km_medians=km_medians)
    drop_first = feature_columns is None
    X = pd.get_dummies(feat_df, columns=CAT_COLS, drop_first=drop_first, dtype=int)
    if feature_columns is not None:
        X = X.reindex(columns=feature_columns, fill_value=0)
    return X
