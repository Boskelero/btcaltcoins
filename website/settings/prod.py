# # website/settings/prod.py
# from .base import *
# import os

# DEBUG = False

# # ── Hosts / CSRF ───────────────────────────────────────────────────────────
# ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["your.domain.com"])
# CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# # If behind a proxy/Cloud Run/Ingress
# SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# USE_X_FORWARDED_HOST = True

# # ── Security (recommended for production) ──────────────────────────────────
# SECURE_SSL_REDIRECT = True
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True
# SECURE_HSTS_SECONDS = 31536000
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_HSTS_PRELOAD = True

# # ── Database (PostgreSQL) ─────────────────────────────────────────────────
# # Option A: DATABASE_URL (preferred). Example:
# # DATABASE_URL=postgres://user:pass@host:5432/dbname
# DATABASE_URL = env("DATABASE_URL", default=None)

# if DATABASE_URL:
#     import dj_database_url
#     DATABASES = {
#         "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600, ssl_require=True)
#     }
# else:
#     # Option B: Explicit envs (works well on Cloud SQL + Cloud Run)
#     # For Cloud SQL Unix socket, set DB_HOST="/cloudsql/project:region:instance"
#     DATABASES = {
#         "default": {
#             "ENGINE": "django.db.backends.postgresql",
#             "NAME": env("DB_NAME"),
#             "USER": env("DB_USER"),
#             "PASSWORD": env("DB_PASSWORD"),
#             "HOST": env("DB_HOST", default="127.0.0.1"),
#             "PORT": env("DB_PORT", default="5432"),
#             "CONN_MAX_AGE": 600,
#         }
#     }

# # ── Static & Media (GCS via django-storages, optional toggle) ─────────────
# # Set USE_GCS=true in your prod .env to enable buckets. Otherwise it will use
# # WhiteNoise for static and local media (simple, but not ideal at scale).
# USE_GCS = env.bool("USE_GCS", default=False)

# if USE_GCS:
#     # requires: pip install django-storages google-cloud-storage
#     INSTALLED_APPS += ["storages"]

#     GS_MEDIA_BUCKET_NAME = env("GS_MEDIA_BUCKET_NAME")
#     GS_STATIC_BUCKET_NAME = env("GS_STATIC_BUCKET_NAME")

#     # If Application Default Credentials are available, this is enough.
#     # For explicit JSON key, set GOOGLE_APPLICATION_CREDENTIALS=/path/key.json
#     # or provide credentials via env in your platform.
#     STORAGES = {
#         "default": {
#             # Media uploads
#             "BACKEND": "storages.backends.gcloud.GoogleCloudStorage",
#             "OPTIONS": {"bucket_name": GS_MEDIA_BUCKET_NAME},
#         },
#         "staticfiles": {
#             # Collected static files
#             "BACKEND": "storages.backends.gcloud.GoogleCloudStorage",
#             "OPTIONS": {"bucket_name": GS_STATIC_BUCKET_NAME},
#         },
#     }

#     # Nice short CDN-style URLs (you can swap to your CDN later)
#     STATIC_URL = f"https://storage.googleapis.com/{GS_STATIC_BUCKET_NAME}/"
#     MEDIA_URL  = f"https://storage.googleapis.com/{GS_MEDIA_BUCKET_NAME}/"

#     # For collectstatic (Django still wants it defined)
#     STATIC_ROOT = BASE_DIR / "staticfiles"

#     # CKEditor will use the "default" storage above (GCS) for uploads
#     # CKEDITOR_5_FILE_STORAGE = not needed; default points to STORAGES["default"]

# else:
#     # Fallback: WhiteNoise + local media (works on a single instance)
#     # pip install whitenoise
#     MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

#     STATIC_URL = "/static/"
#     STATIC_ROOT = BASE_DIR / "staticfiles"

#     # Optional extra directories for collectstatic
#     STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").exists() else []

#     # Let WhiteNoise handle compressed files
#     WHITENOISE_USE_FINDERS = True

#     # Local media (served by your web server or a simple /media route)
#     MEDIA_URL = "/media/"
#     MEDIA_ROOT = BASE_DIR / "media"

#     # Make sure default storage is local when not using GCS
#     DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"

# # ── Logging (minimal, expand as needed) ────────────────────────────────────
# LOGGING = {
#     "version": 1,
#     "disable_existing_loggers": False,
#     "handlers": {
#         "console": {"class": "logging.StreamHandler"},
#     },
#     "root": {
#         "handlers": ["console"],
#         "level": "INFO",
#     },
# }
