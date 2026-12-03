# WheelRate

WheelRate estimates used-car prices from historical Pakistan car listings. The website collects car details, sends them to a Python API, and displays a price estimate from a trained regression model.

## Find your way around

```text
WheelRate/
├── data/       Past car listings used by the project
├── docs/       Presentation guide and plain-English explanations
├── frontend/   Website page, styling, and browser behavior
├── api/        FastAPI routes and request/response rules
├── ml/         Data preparation, model training, and saved artifacts
├── tests/      App verification script
├── Dockerfile  Container build and startup instructions
└── README.md   This quick project map
```

## Explain it in this order

1. Start with `data/`: these are the historical listings the model learns from.
2. Show `ml/features.py`: it prepares car details in a consistent format.
3. Show `ml/train.py`: it trains simple and multiple linear regression models and saves the model files in `ml/artifacts/`.
4. Show `api/main.py`: it loads the saved model, validates submitted details, and returns estimates.
5. Show `frontend/index.html`, `frontend/styles.css`, and `frontend/app.js`: the page, its appearance, and its interactions.
6. Finish with `docs/PROJECT_GUIDE.md` for the full presentation walkthrough.

## Run locally

```bash
python -m ml.train
uvicorn api.main:app --reload
```

Open `http://127.0.0.1:8000` for the website or `http://127.0.0.1:8000/docs` for the interactive API documentation.
