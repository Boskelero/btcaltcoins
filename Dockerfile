# ---------- builder ----------
FROM python:3.12-slim AS builder
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# Build deps only for compiling wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./

# Create a venv with all Python deps (gunicorn should be in requirements.txt)
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -U pip \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ---------- runtime ----------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PORT=8080 DJANGO_SETTINGS_MODULE=website.settings.prod \
    PATH="/opt/venv/bin:$PATH"

# Only runtime OS libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 ca-certificates curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Bring in the ready-to-use virtualenv and your app code
COPY --from=builder /opt/venv /opt/venv
COPY . .

# Normalize line endings once, make the script executable
RUN sed -i 's/\r$//' /app/start.sh && chmod +x /app/start.sh

# Non-root
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080
CMD ["/app/start.sh"]
