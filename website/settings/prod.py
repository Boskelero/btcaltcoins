from .base import *

DEBUG = False
ALLOWED_HOSTS = ['cryptonic.co', 'www.cryptonic.co']

# 🔐 Google Cloud Storage setup (bucket names set in dev.py / prod.py)
from google.auth import default
GS_CREDENTIALS, _ = default()

# Security
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True

# Use GCS static root in production
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')


# Use PostgreSQL (e.g., on PythonAnywhere)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('POSTGRES_NAME'),
        'USER': env('POSTGRES_USER'),
        'PASSWORD': env('POSTGRES_PASSWORD'),
        'HOST': env('POSTGRES_HOST'),
        'PORT': '5432',
    }
}

# Production Google Cloud Storage Images buckets
GS_MEDIA_BUCKET_NAME = 'cryptonic-media-prod'
GS_STATIC_BUCKET_NAME = 'cryptonic-static-prod'