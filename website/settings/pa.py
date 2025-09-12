# website/settings/pa.py
from .base import *
from pathlib import Path

DEBUG = False  # or True while you test on PA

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

# --- IMPORTANT: remove legacy storage settings from base/dev/prod ---
# Django 4.2+: cannot use DEFAULT_FILE_STORAGE/STATICFILES_STORAGE together with STORAGES
try:
    del DEFAULT_FILE_STORAGE
except NameError:
    pass

try:
    del STATICFILES_STORAGE
except NameError:
    pass

# --- Use filesystem storages on PA ---
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# --- CKEditor 5 uploads: force filesystem as well ---
CKEDITOR_5_FILE_STORAGE   = "django.core.files.storage.FileSystemStorage"
CKEDITOR_5_UPLOAD_STORAGE = "django.core.files.storage.FileSystemStorage"
