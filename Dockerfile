# Ready for 100% free deployment on Hugging Face Spaces (Docker SDK) or any container host
FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies first (cached Docker layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY pakistan_used_cars_clean.csv .
COPY ml ./ml
COPY api ./api
COPY frontend ./frontend

# Retrain inside the container so scikit-learn/joblib versions always match 100%
RUN python -m ml.train

# Hugging Face Spaces uses port 7860 and runs safely as a non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 7860

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
