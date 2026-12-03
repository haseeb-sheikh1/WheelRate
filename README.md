# WheelRate — Pakistan Used Car Price Predictor

Scales the **CS-3105 Lab 05 & Lab 06** regression workflow (`pakistan_used_cars_clean.csv`) into a deployable **FastAPI + HTML/CSS/JS** web application.

## Project Structure

- `ml/features.py` — Shared Lab-06 feature engineering (`Age = 2020 - Year`, `KM_k`, `KMs_missing`, `pd.get_dummies(..., drop_first=True)` + `.reindex`).
- `ml/train.py` — Loads all `20,484` rows from `pakistan_used_cars_clean.csv`, fits `Simple LinearRegression (Age only, Lab 05)` and `Multiple LinearRegression (All features, Lab 06)` on an 80/20 split, and saves the trained model + CSV-derived UI options into `ml/artifacts/`.
- `api/main.py` & `api/schemas.py` — FastAPI REST API (`/health`, `/options`, `/predict`, `/docs`) + static frontend hosting.
- `frontend/` — Clean HTML, CSS, and Vanilla JS UI.

## Run Locally (100% Free)

1. Train & save the model artifacts (already pre-generated in `ml/artifacts/`):
   ```bash
   python -m ml.train
   ```
2. Start the FastAPI server + Web UI:
   ```bash
   uvicorn api.main:app --reload
   ```
3. Open in your browser:
   - Web UI: `http://127.0.0.1:8000`
   - Interactive API Docs (Swagger): `http://127.0.0.1:8000/docs`

## Verify the app before deployment

After training the model, run the HTTP smoke checks:

```bash
python tests/verify_app.py
```

The checks exercise the real API routes and static UI files, compare dropdown options with the CSV, test valid predictions (including missing mileage), and confirm invalid requests return HTTP 422.

## Free Cloud Deployment

### Option 1: Hugging Face Spaces (Recommended — Free Docker Space, No Credit Card)
Uses the included `Dockerfile` (port `7860`, auto-trains on build so `scikit-learn` versions match).

### Option 2: Render (Free Web Service)
1. Push this folder to a GitHub repository.
2. Create a **New Web Service** on Render connected to your repo.
3. Build command: `pip install -r requirements.txt && python -m ml.train`
4. Start command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
