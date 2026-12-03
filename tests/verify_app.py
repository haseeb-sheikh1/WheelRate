"""HTTP smoke checks for the WheelRate API, CSV-derived options, and UI."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.main import app


def run_checks() -> None:
    csv = pd.read_csv(PROJECT_ROOT / "data" / "pakistan_used_cars_clean.csv")

    with TestClient(app) as client:
        # Real HTTP route and static-file checks.
        for path, expected in [
            ("/", "text/html"),
            ("/styles.css", "text/css"),
            ("/app.js", "javascript"),
            ("/docs", "text/html"),
        ]:
            response = client.get(path)
            assert response.status_code == 200, (path, response.status_code)
            assert expected in response.headers.get("content-type", "")
            assert response.content
            print(f"GET {path:12s} -> HTTP 200, {len(response.content)} bytes")

        health = client.get("/health")
        assert health.status_code == 200
        h = health.json()
        assert h["status"] == "ok"
        assert h["train_rows"] + h["test_rows"] == len(csv)
        assert h["best_metrics"]["mae_lakh"] >= 0
        assert len(h["model_comparison"]) == 2
        print("GET /health     -> model loaded; training/test counts and metrics valid")

        options_response = client.get("/options")
        assert options_response.status_code == 200
        opts = options_response.json()
        assert set(opts["brands"]) == set(csv["Brand"].unique())
        assert set(opts["fuels"]) == set(csv["Fuel"].unique())
        assert set(opts["conditions"]) == set(csv["Condition"].unique())
        assert set(opts["transaction_types"]) == set(csv["Transaction Type"].unique())
        assert set(opts["registered_cities"]) == set(csv["Registered City"].unique())
        assert opts["year_min"] == int(csv["Year"].min())
        assert opts["year_max"] == int(csv["Year"].max())
        assert opts["km_min"] == int(csv["KMs Driven"].min())
        assert opts["km_max"] == int(csv["KMs Driven"].max())
        for brand, models in csv.groupby("Brand")["Model"].unique().items():
            assert set(opts["brand_models"][brand]) == set(models)
        print(f"GET /options    -> {len(opts['brands'])} brands, CSV categories/ranges match")

        samples = [
            {
                "brand": "Honda", "model": "Civic VTi Oriel Prosmatec", "fuel": "Petrol",
                "condition": "Used", "transaction_type": "Cash", "registered_city": "Karachi",
                "year": 2016, "kms_driven": 60000,
            },
            {
                "brand": "Toyota", "model": "Corolla GLI", "fuel": "Petrol",
                "condition": "Used", "transaction_type": "Cash", "registered_city": "Islamabad",
                "year": 2015, "kms_driven": None,
            },
        ]
        for sample in samples:
            response = client.post("/predict", json=sample)
            assert response.status_code == 200, response.text
            result = response.json()
            assert result["predicted_price_lakh"] >= 0.5
            assert result["predicted_price_pkr"] == round(result["predicted_price_lakh"] * 100_000)
            assert result["range_low_lakh"] <= result["predicted_price_lakh"] <= result["range_high_lakh"]
            assert result["kms_imputed"] is (sample["kms_driven"] is None)
            print(f"POST /predict   -> HTTP 200, {result['predicted_price_lakh']:.2f} lakh, imputed={result['kms_imputed']}")

        invalid_cases = [
            ({**samples[0], "brand": "NotARealBrand"}, "unknown brand"),
            ({**samples[0], "brand": "Toyota"}, "brand/model mismatch"),
            ({**samples[0], "year": 2021}, "year above data range"),
            ({**samples[0], "kms_driven": 50}, "mileage below data range"),
            ({**samples[0], "fuel": "Jet fuel"}, "fuel not in CSV"),
            ({**samples[0], "year": 1988, "brand": "Suzuki", "model": "Mehran VXR"}, "year before model appeared"),
        ]
        for payload, label in invalid_cases:
            response = client.post("/predict", json=payload)
            assert response.status_code == 422, (label, response.status_code, response.text)
            print(f"POST /predict [{label}] -> HTTP 422")

    print("All WheelRate HTTP smoke checks passed.")


if __name__ == "__main__":
    run_checks()
