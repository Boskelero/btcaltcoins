#!/usr/bin/env bash
set -e

echo "Starting BTCAltcoins with DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE:-unset}"

# If using Cloud SQL, wait briefly for the Unix socket to appear
if [ -n "${CLOUD_SQL_CONNECTION_NAME:-}" ]; then
  SOCKET_DIR="/cloudsql/${CLOUD_SQL_CONNECTION_NAME}"
  echo "Waiting for Cloud SQL socket: ${SOCKET_DIR}"
  for i in {1..30}; do
    if [ -d "$SOCKET_DIR" ] || [ -S "$SOCKET_DIR/.s.PGSQL.5432" ]; then
      echo "Cloud SQL socket is ready."
      break
    fi
    sleep 1
  done
fi

# Run migrations with a few retries (useful if DB is just coming up)
MIG_OK=0
for i in 1 2 3 4 5; do
  echo "Running migrate (attempt $i)..."
  if python manage.py migrate --noinput; then
    MIG_OK=1
    break
  fi
  echo "migrate failed; retrying in 5s..."
  sleep 5
done
if [ "$MIG_OK" != "1" ]; then
  echo "WARNING: migrations failed after retries; continuing so the server can start."
fi

# Collect static to GCS if requested
if [ "${COLLECTSTATIC:-0}" = "1" ]; then
  echo "Running collectstatic..."
  python manage.py collectstatic --noinput || echo "collectstatic failed; continuing"
fi

# Start Gunicorn
exec gunicorn website.wsgi:application \
  --bind 0.0.0.0:${PORT:-8080} \
  --workers 2 \
  --worker-class gthread \
  --threads 4 \
  --preload \
  --worker-tmp-dir /dev/shm \
  --keep-alive 75 \
  --graceful-timeout 30 \
  --timeout 90 \
  --max-requests 1000 \
  --max-requests-jitter 100 \
  --access-logfile '-' \
  --log-level info
