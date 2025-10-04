# website/settings/prod.py
from .base import *
import os

DEBUG = False

# --- Public site base & sitemaps (NO trailing slash) ---
SITE_BASE_URL = env("SITE_BASE_URL", default="https://btcaltcoins-479052712499.europe-west1.run.app")
SITEMAP_URLS  = [f"{SITE_BASE_URL}/sitemap.xml"]

# --- Cloud Scheduler → Cloud Run shared secret (string) ---
CRON_SECRET = env("CRON_SECRET", default="replace-with-a-long-random-string")

# --- Optional tuning (can override via env) ---
PUBLISH_BATCH_SIZE = int(env("PUBLISH_BATCH_SIZE", default="10"))
PUBLISH_SOCIAL_DELAY_SECONDS = int(env("PUBLISH_SOCIAL_DELAY_SECONDS", default="10"))

# ── Hosts / CSRF ───────────────────────────────────────────────────────────
# ALLOWED_HOSTS must be hostnames only (no scheme, no trailing slash)
ALLOWED_HOSTS = env.list(
    "ALLOWED_HOSTS",
    default=[
        "btcaltcoins.com",
        "www.btcaltcoins.com",
        "btcaltcoins-479052712499.europe-west1.run.app",
        ".europe-west1.run.app",
    ],
)

CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=[
        "https://btcaltcoins.com",
        "https://www.btcaltcoins.com",
        "https://btcaltcoins-479052712499.europe-west1.run.app",
    ],
)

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
        "PORT": "",  # empty is fine for sockets
        "CONN_MAX_AGE": 300,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "sslmode": "disable",   # local socket, no TLS
            "connect_timeout": 5,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 5,
            "application_name": "btcaltcoins-cloudrun",
        },
    }
}

# ── Static & Media on GCS ──────────────────────────────────────────────────
# Expect these envs set in Cloud Run:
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

# If you actually serve extra app-level static in prod, keep this;
# otherwise you can remove. Safe to leave.
STATICFILES_DIRS = [BASE_DIR / "static"]

# ── Logging ────────────────────────────────────────────────────────────────
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
