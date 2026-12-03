"""Pydantic request and response schemas for the CarsPred FastAPI service."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    brand: str = Field(..., min_length=1)
    model: str = Field(..., min_length=1)
    fuel: str = Field(..., min_length=1)
    condition: str = Field(..., min_length=1)
    transaction_type: str = Field(..., min_length=1)
    registered_city: str = Field(..., min_length=1)
    year: int = Field(..., ge=1915, le=2020)
    kms_driven: Optional[float] = Field(default=None, ge=100, le=1000000)


class MarketStats(BaseModel):
    count: int
    median_lakh: float
    min_year: int
    max_year: int


class PredictResponse(BaseModel):
    predicted_price_lakh: float
    raw_linear_price_lakh: float
    predicted_price_pkr: int
    range_low_lakh: float
    range_high_lakh: float
    baseline_linear_price_lakh: float
    age_used: int
    km_k_used: float
    kms_imputed: bool
    ref_year: int
    intercept_b0: float
    coef_age: float
    coef_km_k: float
    model_name: str
    baseline_model_name: str
    market_stats: Optional[MarketStats] = None
