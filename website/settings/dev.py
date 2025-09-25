# settings/dev.py
from .base import *
import os

# ── Debug / hosts ──────────────────────────────────────────────────────────────
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
# If you access via a custom local domain, add it here:
# ALLOWED_HOSTS += ["btcaltcoins.local"]

INSTALLED_APPS += ["django_browser_reload"]
MIDDLEWARE.insert(0, "django_browser_reload.middleware.BrowserReloadMiddleware")

# ── Database: local Postgres ───────────────────────────────────────────────────
# Uses env vars when available with sensible defaults for local dev.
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

# ── Static & media: local filesystem (no GCS) ──────────────────────────────────
# IMPORTANT: only one STATICFILES_STORAGE should be set; use default local storage.
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]  # where your source static files live
STATIC_ROOT = BASE_DIR / "staticfiles"    # where 'collectstatic' will output

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ── Email (optional sane defaults for dev) ─────────────────────────────────────
# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ── Security (dev-friendly) ───────────────────────────────────────────────────
CSRF_TRUSTED_ORIGINS = [
    "http://localhost",
    "http://127.0.0.1",
]

# ── Turn off any cloud storage/backends in dev ─────────────────────────────────
# If your base.py sets GCS-related storages, ensure they are NOT used in dev:
# STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
# DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"

# ── Logging (optional, helpful in dev) ─────────────────────────────────────────
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        # keep Django request logs visible
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        # quiet third-party libs
        "telethon": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "pyrogram": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
