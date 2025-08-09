# Use a slim python base to keep image small but allow apt packages
FROM python:3.11-slim

# Prevent Python from writing .pyc and forcing stdout flush
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Install system packages needed by psycopg2, lxml, Pillow, etc.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc \
    libpq-dev \
    libxml2-dev libxslt1-dev \
    libjpeg62-turbo-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Workdir
WORKDIR /app

# Copy and install dependencies first (leverage Docker layer caching)
COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy the app
COPY . /app

# Cloud Run provides PORT
ENV PORT=8080 \
    DJANGO_SETTINGS_MODULE=website.settings.prod

# Optional: collect static at build time if you want (or do it in a Job)
# RUN python manage.py collectstatic --noinput

# Use gunicorn as the server
CMD gunicorn website.wsgi:application --bind 0.0.0.0:${PORT} --workers 3 --timeout 120
