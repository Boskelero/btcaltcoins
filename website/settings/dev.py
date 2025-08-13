from .base import *
from google.oauth2 import service_account

DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

INSTALLED_APPS += ["django_browser_reload"]
MIDDLEWARE.insert(0, "django_browser_reload.middleware.BrowserReloadMiddleware")

# 🔐 Google Cloud Storage setup (bucket names set in dev.py / prod.py)
GS_CREDENTIALS = service_account.Credentials.from_service_account_file(
    os.path.join(BASE_DIR, 'credentials', 'gcp-key.json')
)

# ✅ Cloud static & media via GCS
STATICFILES_STORAGE = 'articles.storage.StaticStorage'

# PostgreSQL DB for local development
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'cryptonic_dev',
        'USER': 'postgres',
        'PASSWORD': env('POSTGRES_PASSWORD'),
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

# ✅ Google Cloud bucket names
GS_MEDIA_BUCKET_NAME = 'cryptonic-media-dev'
GS_STATIC_BUCKET_NAME = 'cryptonic-static-dev'

# dev.py
# IMPORTANT: use ONLY ONE STATICFILES_STORAGE in this file
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"] 