# website/settings/pa.py
from .base import *
from pathlib import Path
from google.oauth2 import service_account
import os

DEBUG = False
ALLOWED_HOSTS = ["yosefLotter.pythonanywhere.com"]

# ── DB: SQLite on PA ───────────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ── Static (on disk) ──────────────────────────────────────────────
STATIC_URL  = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]  # if you have /static/ in repo

# Remove legacy storage settings to avoid conflicts with STORAGES
for _name in ("DEFAULT_FILE_STORAGE", "STATICFILES_STORAGE"):
    try:
        del globals()[_name]
    except KeyError:
        pass

# ── Media: Google Cloud Storage ───────────────────────────────────
# Put your service-account JSON at: /home/<user>/cryptonic/credentials/gcp-key.json
GS_CREDENTIALS = service_account.Credentials.from_service_account_file(
    BASE_DIR / "credentials" / "gcp-key.json"
)

GS_MEDIA_BUCKET_NAME = os.environ.get("GS_MEDIA_BUCKET_NAME", "cryptonic-media-dev")

# Use GCS for default storage (media) and filesystem for staticfiles
STORAGES = {
    "default": {
        "BACKEND": "storages.backends.gcloud.GoogleCloudStorage",
        "OPTIONS": {
            "bucket_name": GS_MEDIA_BUCKET_NAME,
            "credentials": GS_CREDENTIALS,
            # optional: "location": "media",  # folder prefix in the bucket
        },
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Public URL for media files served from GCS (works with public bucket)
MEDIA_URL = f"https://storage.googleapis.com/{GS_MEDIA_BUCKET_NAME}/"

# CKEditor 5 should upload to the default storage (GCS)
CKEDITOR_5_UPLOAD_STORAGE = "django.core.files.storage.DefaultStorage"
CKEDITOR_5_FILE_STORAGE   = "django.core.files.storage.DefaultStorage"
