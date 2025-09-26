# settings/dev.py
from .base import *
import os
from google.oauth2 import service_account

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

INSTALLED_APPS += ["storages", "django_browser_reload"]
MIDDLEWARE.insert(0, "django_browser_reload.middleware.BrowserReloadMiddleware")

# ── GCS buckets (dev) ─────────────────────────────────────────────────
GS_MEDIA_BUCKET_NAME  = "btcaltcoins-dev-media"
GS_STATIC_BUCKET_NAME = "btcaltcoins-dev-static"

# Public, non-expiring URLs
GS_QUERYSTRING_AUTH = False
GS_DEFAULT_ACL = None
GS_FILE_OVERWRITE = False

# Point django-storages at your service account key (local dev only!)
GS_KEY_PATH = BASE_DIR / "credentials" / "gcp-key.json"
if os.path.exists(GS_KEY_PATH):
    GS_CREDENTIALS = service_account.Credentials.from_service_account_file(str(GS_KEY_PATH))
# (If you prefer env var instead, omit the above and set GOOGLE_APPLICATION_CREDENTIALS.)

# Hook up your custom storage classes
STORAGES = {
    "default": {      # FileField / ImageField uploads
        "BACKEND": "articles.storage.MediaStorage",
    },
    "staticfiles": {  # collectstatic target
        "BACKEND": "articles.storage.StaticStorage",
    },
}
CKEDITOR_5_FILE_STORAGE = "articles.storage.CKEditorGCSStorage"

# Public base URLs (clean, cacheable)
STATIC_URL = f"https://storage.googleapis.com/{GS_STATIC_BUCKET_NAME}/"
MEDIA_URL  = f"https://storage.googleapis.com/{GS_MEDIA_BUCKET_NAME}/"

# Where collectstatic reads from locally
STATICFILES_DIRS = [BASE_DIR / "static"]

# ── DB (local) ────────────────────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", default="btcaltcoins_dev"),
        "USER": env("POSTGRES_USER", default="postgres"),
        "PASSWORD": env("POSTGRES_PASSWORD", default="postgres"),
        "HOST": env("POSTGRES_HOST", default="localhost"),
        "PORT": env("POSTGRES_PORT", default="5432"),
    }
}

CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "telethon": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "pyrogram": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend" 
DEFAULT_FROM_EMAIL = "no-reply@btcaltcoins.com"