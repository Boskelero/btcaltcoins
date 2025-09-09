# Use a slim python base to keep image small but allow apt packages
FROM python:3.11-slim

# Prevent .pyc, force stdout flush, and set timezone
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Jerusalem

# Install deps (+ tzdata for system timezone) in one layer
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      build-essential gcc \
      libpq-dev \
      libxml2-dev libxslt1-dev \
      libjpeg62-turbo-dev zlib1g-dev \
      tzdata \
 && ln -fs /usr/share/zoneinfo/$TZ /etc/localtime \
 && dpkg-reconfigure -f noninteractive tzdata \
 && rm -rf /var/lib/apt/lists/*

# Workdir
WORKDIR /app

# Dependencies first (leverage Docker layer caching)
COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install -r requirements.txt

# App code
COPY . /app

# Cloud Run provides PORT
ENV PORT=8080 \
    DJANGO_SETTINGS_MODULE=website.settings.prod

# Optional: collect static at build time
# RUN python manage.py collectstatic --noinput

# Web server
CMD gunicorn website.wsgi:application --bind 0.0.0.0:${PORT} --workers 3 --timeout 120
