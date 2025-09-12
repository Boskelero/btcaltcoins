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
STATICFILES_STORAGE = 'articles.storage.StaticStorage'

# If needed:
# CSRF_TRUSTED_ORIGINS = ["https://yosefLotter.pythonanywhere.com"]
