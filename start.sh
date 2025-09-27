#!/usr/bin/env bash
set -e

# Optional: show where we are
echo "Starting BTCAltcoins with DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE:-unset}"

# Run database migrations
python manage.py migrate --noinput

# Collect static to GCS only if explicitly requested
if [ "${COLLECTSTATIC:-0}" = "1" ]; then
  echo "Running collectstatic..."
  python manage.py collectstatic --noinput
fi

# Start Gunicorn (adjust module path if your wsgi is different)
exec gunicorn website.wsgi:application \
  --bind 0.0.0.0:${PORT:-8080} \
  --workers 3 \
  --timeout 120
