import os
from pathlib import Path
import environ
from django.contrib.messages import constants as messages

# Load environment variables
env = environ.Env(
    DEBUG=(bool, False)
)

# Set base directory and load .env file once
BASE_DIR = Path(__file__).resolve().parent.parent.parent
environ.Env.read_env(BASE_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_KEY")

LOGIN_URL = '/account/login/'
LOGIN_REDIRECT_URL = '/authors/dashboard/'
LOGOUT_REDIRECT_URL = '/'

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env("SECRET_KEY")

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'django.contrib.sitemaps',
    'django_extensions',
    'articles',
    'authors',
    'banners',
    'chatgpt',
    'email_marketing',
    'help_desk',
    'image_generator',
    'prompts',
    'staff_portal',
    'tokenomics',
    'telegram_bot',
    'twitter_bot',
    'ckeditor_uploader',
    'django_ckeditor_5',
    'django_select2',
    'taggit',
    'storages',
    'django_cotton',
    'rest_framework',
    'widget_tweaks',
]

SITE_ID = 1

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

ROOT_URLCONF = 'website.urls'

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

WSGI_APPLICATION = 'website.wsgi.application'

# Default DB (override in dev/prod)
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.dummy',
        'NAME': 'You must override DATABASES in dev.py or prod.py',
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
USE_I18N = True
USE_L10N = True
USE_TZ = True   
TIME_ZONE = 'Asia/Jerusalem'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

STATIC_URL = '/static/'
MEDIA_URL = '/media/'

MESSAGE_TAGS = {
    messages.DEBUG:   "secondary",
    messages.INFO:    "info",
    messages.SUCCESS: "success",
    messages.WARNING: "warning",
    messages.ERROR:   "danger",
}

DEFAULT_FILE_STORAGE = 'articles.storage.MediaStorage'
STATICFILES_STORAGE = 'articles.storage.StaticStorage'
CKEDITOR_5_FILE_STORAGE = 'articles.storage.CKEditorGCSStorage'
GS_QUERYSTRING_AUTH = False

# ✅ CKEditor config
customColorPalette = [
    {'color': 'hsl(4, 90%, 58%)', 'label': 'Red'},
    {'color': 'hsl(340, 82%, 52%)', 'label': 'Pink'},
    {'color': 'hsl(291, 64%, 42%)', 'label': 'Purple'},
    {'color': 'hsl(262, 52%, 47%)', 'label': 'Deep Purple'},
    {'color': 'hsl(231, 48%, 48%)', 'label': 'Indigo'},
    {'color': 'hsl(207, 90%, 54%)', 'label': 'Blue'},
]


CKEDITOR_5_CONFIGS = {
    "extends": {
        "language": "en",

        # Block toolbar
        "blockToolbar": [
            "paragraph", "heading1", "heading2", "heading3", "|",
            "bulletedList", "numberedList", "|",
            "blockQuote", "link", "htmlEmbed", "mediaEmbed"
        ],

        # Main toolbar
        "toolbar": [
            "htmlEmbed", "heading", "|", "alignment", "outdent", "indent", "|",
            "bold", "italic", "highlight", "|", "sourceEditing", "insertImage", "|",
            "blockQuote", "link", "imageUpload", "|", "mediaEmbed", "removeFormat",
            "insertTable", "bulletedList", "numberedList"
        ],

        # Image options
        "image": {
            "toolbar": [
                "imageTextAlternative", "imageStyle:alignLeft",
                "imageStyle:alignCenter", "imageStyle:alignRight"
            ],
            "styles": ["alignLeft", "alignRight", "alignCenter"],
        },

        # Media embed (fix YouTube preview)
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
                    # CKEditor evals this arrow function to render the preview iframe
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
                # You can add more providers (e.g., Vimeo) here if you like.
            ]
        },

        # Table options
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

        # Headings
        "heading": {
            "options": [
                {"model": "paragraph", "title": "Paragraph", "class": "ck-heading_paragraph"},
                {"model": "heading1", "view": "h1", "title": "Heading 1", "class": "ck-heading_heading1"},
                {"model": "heading2", "view": "h2", "title": "Heading 2", "class": "ck-heading_heading2"},
                {"model": "heading3", "view": "h3", "title": "Heading 3", "class": "ck-heading_heading3"},
                {"model": "heading4", "view": "h4", "title": "Heading 4", "class": "ck-heading_heading4"}
            ]
        },

        # Links: one manual toggle = nofollow + new window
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

        # Paste sanitization (dark-mode friendly)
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

    # Lists
    "list": {
        "properties": {"styles": "true", "startIndex": "true", "reversed": "true"}
    }
}





TAGGIT_CASE_INSENSITIVE = True
TAGGIT_SLUGIFY = "articles.settings.slugify_lower"

# External service tokens (optional)
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
BOT_CHAT_ID = "@CryptonicNewsChannel"
CRYPTORANK_API_TOKEN = env('CRYPTORANK_API_TOKEN', default='')

TWITTER_API_KEY = env('TWITTER_API_KEY', default='')
TWITTER_API_KEY_SECRET = env('TWITTER_API_KEY_SECRET', default='')
TWITTER_ACCESS_TOKEN = env('TWITTER_ACCESS_TOKEN', default='')
TWITTER_ACCESS_TOKEN_SECRET = env('TWITTER_ACCESS_TOKEN_SECRET', default='')
TWITTER_BEARER_TOKEN = env('TWITTER_BEARER_TOKEN', default='')

# Security headers
SECURE_BROWSER_XSS_FILTER = True          # Add X-XSS-Protection header
SECURE_CONTENT_TYPE_NOSNIFF = True        # Prevent content type sniffing
X_FRAME_OPTIONS = "DENY"                  # Prevent clickjacking

