# settings/dev.py
from .base import *
import os
from google.oauth2 import service_account

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

INSTALLED_APPS += ["storages", "django_browser_reload"]
MIDDLEWARE.insert(0, "django_browser_reload.middleware.BrowserReloadMiddleware")

# ── GCS buckets (for MEDIA only in dev) ───────────────────────────────────────
GS_MEDIA_BUCKET_NAME  = "btcaltcoins-media-dev"
GS_STATIC_BUCKET_NAME = "btcaltcoins-static-dev"  # defined but NOT used in dev

GS_QUERYSTRING_AUTH = False
GS_DEFAULT_ACL = None
GS_FILE_OVERWRITE = False

# Local service account (dev only). Alternatively set GOOGLE_APPLICATION_CREDENTIALS.
GS_KEY_PATH = BASE_DIR / "credentials" / "gcp-key.json"
if os.path.exists(GS_KEY_PATH):
    GS_CREDENTIALS = service_account.Credentials.from_service_account_file(str(GS_KEY_PATH))

# ── STORAGE BACKENDS ─────────────────────────────────────────────────────────
# Local static, GCS media (Option A)
STORAGES = {
    # MEDIA (uploads) -> GCS
    "default": {"BACKEND": "articles.storage.MediaStorage"},
    # STATIC -> local filesystem in dev
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# CKEditor uploads go to the same GCS media bucket/prefix
CKEDITOR_5_FILE_STORAGE = "articles.storage.CKEditorGCSStorage"

# ── URLS ─────────────────────────────────────────────────────────────────────
# Static served locally in dev
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]     # your source static
STATIC_ROOT = BASE_DIR / "staticfiles"       # collectstatic target (optional in dev)

# Media served from public GCS bucket
MEDIA_URL  = f"https://storage.googleapis.com/{GS_MEDIA_BUCKET_NAME}/"

# ── DB (local) ───────────────────────────────────────────────────────────────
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

