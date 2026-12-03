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

## Deploy on Vercel Hobby

This project is configured for Vercel's Python/FastAPI runtime. Hobby is Vercel's free plan for personal projects. The Python runtime is currently in beta; the included `.python-version` and pinned requirements keep the deployed model compatible with the saved training artifact.

1. Push the project to a GitHub repository.
2. In Vercel, choose **Add New → Project** and import that repository.
3. Select the **Hobby** plan. Do not start a Pro trial or enter a paid plan flow.
4. Keep the framework preset as **FastAPI**. Leave Build Command and Output Directory at their defaults; `vercel.json` includes the frontend files and trained model files used by the app.
5. Deploy. Check `/`, `/docs`, `/health`, and submit one prediction on the generated site.

The account and plan screens can vary; if Vercel also asks for a card before enabling Hobby, stop there and do not enter payment details. The generated free deployment is for personal/non-commercial use and is subject to Vercel's Hobby usage limits. Saved estimates stay in each visitor's browser.
