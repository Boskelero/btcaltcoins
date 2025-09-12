from .base import *
import os

DEBUG = False

ALLOWED_HOSTS = [".run.app"]  # add your custom domain later if you map one

CSRF_TRUSTED_ORIGINS = [
    "https://*.run.app",
    "https://cryptonic-web-540632410326.europe-west1.run.app",
]

# Cloud Run proxies HTTPS -> HTTP in the container
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# --- Google Cloud Storage credentials (safe fallback locally) ---
try:
    from google.auth import default as google_auth_default
    GS_CREDENTIALS, _ = google_auth_default()
except Exception:
    GS_CREDENTIALS = None  # django-storages will fall back to ADC if available

# --- Security ---
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
# Optional but recommended once you confirm HTTPS-only works everywhere:
# SECURE_HSTS_SECONDS = 31536000
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_HSTS_PRELOAD = True

# --- Database (Cloud SQL over Unix socket) ---
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_CONNECTION_NAME = os.environ["DB_CONNECTION_NAME"]  # project:region:instance

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": DB_NAME,
        "USER": DB_USER,
        "PASSWORD": DB_PASSWORD,
        "HOST": f"/cloudsql/{DB_CONNECTION_NAME}",
        "PORT": "5432",
    }
}

# --- Buckets (must exist & service account must have permissions) ---
GS_MEDIA_BUCKET_NAME = "cryptonic-media-prod"
GS_STATIC_BUCKET_NAME = "cryptonic-static-prod"

# static served from GCS
STATIC_URL = f"https://storage.googleapis.com/{GS_STATIC_BUCKET_NAME}/"
# or with your own domain/CDN later

# not used for serving when using GCS, but Django wants it set
STATIC_ROOT = BASE_DIR / "staticfiles"

SECURE_HSTS_SECONDS = 31536000      # 1 year; enforce HTTPS
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

SECURE_SSL_REDIRECT = True          # Redirect all HTTP → HTTPS
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
