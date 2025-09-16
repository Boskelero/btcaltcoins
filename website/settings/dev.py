# website/settings/dev.py
from .base import *
from pathlib import Path

DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

# Database: keep SQLite (already set in base.py). You can override here if needed.

# Static & Media (local)
# Optional: if you keep a /static folder in your repo for local assets
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []

# Ensure media root is set (also set in base.py)
MEDIA_ROOT = BASE_DIR / "media"

# Force local file storage explicitly (not strictly necessary after cleaning base.py,
# but harmless and makes intent clear)
DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"

# Make sure CKEditor 5 uses local storage in dev
CKEDITOR_5_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"
# or: CKEDITOR_5_CUSTOM_STORAGE = None
