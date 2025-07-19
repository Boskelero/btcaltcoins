from .base import *

DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Only add LiveReload middleware if livereload is installed
try:
    import livereload
    MIDDLEWARE += ['livereload.middleware.LiveReloadScript']
except ImportError:
    pass

# Local static files folder for dev
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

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

# Development Google Cloud Storage buckets
GS_MEDIA_BUCKET_NAME = 'cryptonic-images-dev'
GS_STATIC_BUCKET_NAME = 'cryptonic-static-files-dev'

