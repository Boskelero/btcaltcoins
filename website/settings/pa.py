from .base import *

DEBUG = False  # or True while testing on PA

ALLOWED_HOSTS = [
    "yosefLotter.pythonanywhere.com",  # <- your PA domain
]

# Use SQLite on PA for simplicity
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # BASE_DIR comes from base.py
    }
}

STATIC_ROOT = BASE_DIR / "staticfiles"

# If needed:
# CSRF_TRUSTED_ORIGINS = ["https://yosefLotter.pythonanywhere.com"]
