from .base import *
import os
from google.auth import default

DEBUG = False

ALLOWED_HOSTS = ['.run.app']


CSRF_TRUSTED_ORIGINS = [
    'https://*.run.app',
]

# 🔐 Google Cloud Storage setup (bucket names set in dev.py / prod.py)
GS_CREDENTIALS, _ = default()

# Security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True


# Cloud SQL via Unix socket
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': f"/cloudsql/{os.getenv('DB_CONNECTION_NAME')}",
        'PORT': '5432',
        'CONN_MAX_AGE': 60,
    }
}

# Production Google Cloud Storage Images buckets
GS_MEDIA_BUCKET_NAME = 'cryptonic-media-prod'
GS_STATIC_BUCKET_NAME = 'cryptonic-static-prod'

# A STATIC_ROOT is fine even if you store static in GCS
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')