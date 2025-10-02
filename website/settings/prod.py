# website/settings/prod.py
from .base import *
import os

DEBUG = False

# ── Hosts / CSRF ───────────────────────────────────────────────────────────
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[
    "btcaltcoins.com", "www.btcaltcoins.com"
])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[
    "https://btcaltcoins.com",
    "https://www.btcaltcoins.com",
])
# Cloud Run sits behind a proxy
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# ── Security hardening ─────────────────────────────────────────────────────
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# ── Database: Cloud SQL Postgres via Unix domain socket ────────────────────
DB_NAME = env("DATABASE_NAME")
DB_USER = env("DATABASE_USER")
DB_PASSWORD = env("DATABASE_PASSWORD")
CLOUD_SQL_CONNECTION_NAME = env("CLOUD_SQL_CONNECTION_NAME")  # PROJECT:REGION:INSTANCE

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": DB_NAME,
        "USER": DB_USER,
        "PASSWORD": DB_PASSWORD,
        "HOST": f"/cloudsql/{CLOUD_SQL_CONNECTION_NAME}",  # Unix socket
        "PORT": "",  # optional with socket; empty string or None is fine
        "CONN_MAX_AGE": 300,            # keep connections warm
        "CONN_HEALTH_CHECKS": True,     # Django 4.2+: validate stale conns
        "OPTIONS": {
            "sslmode": "disable",       # socket = local, no TLS needed
            "connect_timeout": 5,       # fail fast instead of hanging
            # TCP keepalives (psycopg2) – helps long-lived connections
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 5,
            # Optional: server-side query timeouts to avoid stuck workers
            # "options": "-c statement_timeout=30000 -c idle_in_transaction_session_timeout=30000",
            "application_name": "btcaltcoins-cloudrun",
        },
    }
}


# ── Static & Media on GCS ──────────────────────────────────────────────────
# Buckets provided via env from Google:
#   GS_STATIC_BUCKET=btcaltcoins-static-prod
#   GS_MEDIA_BUCKET=btcaltcoins-media-prod
STORAGES = {
    "default": {  # MEDIA
        "BACKEND": "storages.backends.gcloud.GoogleCloudStorage",
        "OPTIONS": {"bucket_name": env("GS_MEDIA_BUCKET")},
    },
    "staticfiles": {  # STATIC
        "BACKEND": "storages.backends.gcloud.GoogleCloudStorage",
        "OPTIONS": {"bucket_name": env("GS_STATIC_BUCKET")},
    },
}

GS_DEFAULT_ACL = None
GS_FILE_OVERWRITE = False
GS_QUERYSTRING_AUTH = False

STATIC_URL = f"https://storage.googleapis.com/{env('GS_STATIC_BUCKET')}/"
MEDIA_URL  = f"https://storage.googleapis.com/{env('GS_MEDIA_BUCKET')}/"
STATICFILES_DIRS = [BASE_DIR / "static"] 


# ── Logging ────────────────────────────────────────────────────────────────
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
