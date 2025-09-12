from .base import *

DEBUG = False 

ALLOWED_HOSTS = [
    "yosefLotter.pythonanywhere.com", 
]

# Use SQLite on PA for simplicity
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  
    }
}

STATIC_ROOT = BASE_DIR / "staticfiles"

# If needed:
# CSRF_TRUSTED_ORIGINS = ["https://yosefLotter.pythonanywhere.com"]
