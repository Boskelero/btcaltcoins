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

# Install Python deps first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && pip install --no-cache-dir gunicorn

# Copy the whole project (manage.py, start.sh, app code)
COPY . /app

# Normalize Windows line endings in start.sh and make it executable
# Do this BEFORE switching to non-root
RUN sed -i 's/\r$//' /app/start.sh && chmod +x /app/start.sh

# Create a non-root user and own the app dir
RUN useradd -m appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080
# Workdir is /app, so this runs ./start.sh
CMD ["./start.sh"]
