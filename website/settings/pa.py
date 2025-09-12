from .base import *
from pathlib import Path

DEBUG = False
ALLOWED_HOSTS = ["yosefLotter.pythonanywhere.com"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL  = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Force CKEditor 5 to use local filesystem on PA
CKEDITOR_5_FILE_STORAGE   = "django.core.files.storage.FileSystemStorage"
CKEDITOR_5_UPLOAD_STORAGE = "django.core.files.storage.FileSystemStorage"
