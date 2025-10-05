# website/settings/base.py
import os
from pathlib import Path
import environ
from django.contrib.messages import constants as messages

# ── Paths & env ─────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")
CRON_SECRET = env("CRON_SECRET", default="")
# ── Core ───────────────────────────────────────────────────────────────────
SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["127.0.0.1", "localhost"])

SITE_ID = 1
TIME_ZONE = "Asia/Jerusalem"
USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en-us"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "/account/login/"
LOGIN_REDIRECT_URL = "/authors/dashboard/"
LOGOUT_REDIRECT_URL = "/"

# ── Installed apps ─────────────────────────────────────────────────────────
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "django.contrib.sitemaps",

    "django_extensions",
    "django_select2",
    "taggit",
    "rest_framework",
    "widget_tweaks",

    # Editors
    "ckeditor_uploader",
    "django_ckeditor_5",

    # Your apps
    "articles",
    "authors",
    "banners",
    "chatgpt",
    "email_marketing",
    "help_desk",
    "image_generator",
    "prompts",
    "staff_portal",
    "tokenomics",
    "telegram_bot",
    "twitter_bot",

    # Optional util (kept since you had it)
    "django_cotton",
    'storages',

]

# ── Middleware ──────────────────────────────────────────────────────────────
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",

    "banners.middleware.BotFlagMiddleware",
    "banners.middleware.RobotsHeaderMiddleware",
    "website.middleware.NoIndexForPrivatePathsMiddleware",
]

ROOT_URLCONF = "website.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "articles.utils.context_processors.global_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "website.wsgi.application"

# ── Database (standard default; dev can override) ───────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "btcaltcoins-inproc",
    }
}

# ── Static & Media (local defaults) ────────────────────────────────────────
STATIC_URL = "/static/"
MEDIA_URL = "/media/"
# STATICFILES_DIRS can be added in dev if you keep a /static folder in repo
MEDIA_ROOT = BASE_DIR / "media"

# Do NOT force cloud storage here. Keep default local filesystem.
# DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"

# ── CKEditor 5 (kept; uses default local storage) ──────────────────────────
# If you previously used CKEDITOR_5_FILE_STORAGE = 'articles.storage.CKEditorGCSStorage'
# remove/avoid it here so local dev uses FileSystemStorage by default.
# CKEditor config (your original, unchanged):
customColorPalette = [
    {"color": "hsl(4, 90%, 58%)", "label": "Red"},
    {"color": "hsl(340, 82%, 52%)", "label": "Pink"},
    {"color": "hsl(291, 64%, 42%)", "label": "Purple"},
    {"color": "hsl(262, 52%, 47%)", "label": "Deep Purple"},
    {"color": "hsl(231, 48%, 48%)", "label": "Indigo"},
    {"color": "hsl(207, 90%, 54%)", "label": "Blue"},
]

CKEDITOR_5_CONFIGS = {
    "extends": {
        "language": "en",
        "blockToolbar": [
            "paragraph", "heading1", "heading2", "heading3", "|",
            "bulletedList", "numberedList", "|",
            "blockQuote", "link", "htmlEmbed", "mediaEmbed"
        ],
        "toolbar": [
            "htmlEmbed", "heading", "|", "alignment", "outdent", "indent", "|",
            "bold", "italic", "highlight", "|", "sourceEditing", "insertImage", "|",
            "blockQuote", "link", "imageUpload", "|", "mediaEmbed", "removeFormat",
            "insertTable", "bulletedList", "numberedList"
        ],
        "image": {
            "toolbar": [
                "imageTextAlternative", "imageStyle:alignLeft",
                "imageStyle:alignCenter", "imageStyle:alignRight"
            ],
            "styles": ["alignLeft", "alignRight", "alignCenter"],
        },
        "mediaEmbed": {
            "previewsInData": True,
            "extraProviders": [
                {
                    "name": "youtube",
                    "url": [
                        r"^https?:\/\/(?:www\.)?youtube\.com\/watch\?v=([\w\-]{11}).*",
                        r"^https?:\/\/youtu\.be\/([\w\-]{11}).*",
                        r"^https?:\/\/(?:www\.)?youtube\.com\/embed\/([\w\-]{11}).*",
                        r"^https?:\/\/(?:www\.)?youtube\.com\/shorts\/([\w\-]{11}).*"
                    ],
                    "html": (
                        "match => {"
                        "  const id = match[1];"
                        "  return ("
                        "    '<div class=\"ck-media__wrapper\">'"
                        "    + '<iframe src=\"https://www.youtube-nocookie.com/embed/' + id + '\"'"
                        "    + ' frameborder=\"0\" allow=\"accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share\"'"
                        "    + ' allowfullscreen></iframe>'"
                        "    + '</div>'"
                        "  );"
                        "}"
                    )
                }
            ]
        },
        "table": {
            "contentToolbar": [
                "tableColumn", "tableRow", "mergeTableCells",
                "tableProperties", "tableCellProperties"
            ],
            "tableProperties": {
                "borderColors": customColorPalette,
                "backgroundColors": customColorPalette
            },
            "tableCellProperties": {
                "borderColors": customColorPalette,
                "backgroundColors": customColorPalette
            }
        },
        "heading": {
            "options": [
                {"model": "paragraph", "title": "Paragraph", "class": "ck-heading_paragraph"},
                {"model": "heading1", "view": "h1", "title": "Heading 1", "class": "ck-heading_heading1"},
                {"model": "heading2", "view": "h2", "title": "Heading 2", "class": "ck-heading_heading2"},
                {"model": "heading3", "view": "h3", "title": "Heading 3", "class": "ck-heading_heading3"},
                {"model": "heading4", "view": "h4", "title": "Heading 4", "class": "ck-heading_heading4"}
            ]
        },
        "link": {
            "addTargetToExternalLinks": False,
            "defaultProtocol": "https://",
            "decorators": {
                "nofollowBlank": {
                    "mode": "manual",
                    "label": "No-Follow + New window",
                    "attributes": {
                        "target": "_blank",
                        "rel": "nofollow noopener noreferrer",
                        "data-nfb": "1"
                    }
                }
            }
        },
        "htmlSupport": {
            "disallow": [
                {"name": "span", "styles": {"color": True}},
                {"name": "span", "styles": {"background-color": True}},
                {"name": "a",    "styles": {"color": True, "background-color": True}},
                {"name": "a",    "styles": {"text-decoration": True}},
                {"name": "span", "styles": {"text-decoration": True}},
                {"name": "a",    "styles": {"border-bottom": True}},
                {"name": "span", "styles": {"border-bottom": True}},
            ],
            "allow": [
                {"name": "a", "attributes": {"href": True, "target": True, "rel": True,
                                             "class": True, "data-nfb": True, "data-nu": True}}
            ]
        },
    },
    "list": {
        "properties": {"styles": "true", "startIndex": "true", "reversed": "true"}
    }
}

# ── Taggit ─────────────────────────────────────────────────────────────────
TAGGIT_CASE_INSENSITIVE = True
TAGGIT_SLUGIFY = "articles.settings.slugify_lower"

# ── External tokens (optional) ─────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_KEY")

TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", default="")
TELEGRAM_CHAT_ID   = env("TELEGRAM_CHAT_ID", default="") 

CRYPTORANK_API_TOKEN = env("CRYPTORANK_API_TOKEN", default="")

TWITTER_API_KEY = env("TWITTER_API_KEY", default="")
TWITTER_API_KEY_SECRET = env("TWITTER_API_KEY_SECRET", default="")
TWITTER_ACCESS_TOKEN = env("TWITTER_ACCESS_TOKEN", default="")
TWITTER_ACCESS_TOKEN_SECRET = env("TWITTER_ACCESS_TOKEN_SECRET", default="")
TWITTER_BEARER_TOKEN = env("TWITTER_BEARER_TOKEN", default="")

# ── Messages & security headers ────────────────────────────────────────────
MESSAGE_TAGS = {
    messages.DEBUG:   "secondary",
    messages.INFO:    "info",
    messages.SUCCESS: "success",
    messages.WARNING: "warning",
    messages.ERROR:   "danger",
}
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"


MINDORBIT_REACT_ENDPOINT = env("MINDORBIT_REACT_ENDPOINT", default=None)  # e.g. https://mindorbit.org/api/telegram/react
MINDORBIT_API_KEY        = env("MINDORBIT_API_KEY", default=None) 
