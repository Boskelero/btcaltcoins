from .base import *
from pathlib import Path

DEBUG = False  # or True while testing

ALLOWED_HOSTS = ["yosefLotter.pythonanywhere.com"]  # <-- your PA domain

# Use SQLite on PA for simplicity
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Static & media
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# CKEditor 5: use local filesystem for uploads on PA
CKEDITOR_5_UPLOAD_STORAGE = "django.core.files.storage.FileSystemStorage"
# (Optional) If you had a custom config dict before, keep it:
# CKEDITOR_5_CONFIGS = {...}
