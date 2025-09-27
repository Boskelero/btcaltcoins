# Dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    DJANGO_SETTINGS_MODULE=website.settings.prod

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install deps first
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && pip install --no-cache-dir gunicorn

# Copy the whole project (including start.sh and manage.py in repo root)
COPY . .

# Create user, fix ownership, and make script executable (as root)
RUN useradd -m appuser \
 && chown -R appuser:appuser /app \
 && chmod +x /app/start.sh

# Drop privileges
USER appuser

EXPOSE 8080
CMD ["/app/start.sh"]
