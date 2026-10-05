FROM python:3.11-slim

# --- Security: run as non-root ---
RUN groupadd -r aiservice && useradd -r -g aiservice aiservice

WORKDIR /app

# Install dependencies (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Switch to non-root
USER aiservice

# Render injects PORT; default to 8000 for local compose
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
