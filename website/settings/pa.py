from .base import *
from pathlib import Path

DEBUG = False  # or True while testing on PA

ALLOWED_HOSTS = ["yosefLotter.pythonanywhere.com"]

# --- DB: SQLite on PA for simplicity ---
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# --- Static & Media ---
STATIC_URL  = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL   = "/media/"
MEDIA_ROOT  = BASE_DIR / "media"

# --- Force filesystem storages (Django 4.2+: STORAGES overrides *everything*) ---
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# --- CKEditor 5 uploads: also force filesystem ---
CKEDITOR_5_FILE_STORAGE   = "django.core.files.storage.FileSystemStorage"
CKEDITOR_5_UPLOAD_STORAGE = "django.core.files.storage.FileSystemStorage"

# If you had dev-only tools like django_browser_reload, don't add them here.
