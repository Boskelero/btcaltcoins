# core/urls.py
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from articles.sitemaps import ArticlesSitemap, StaticSitemap

# ──────────────────────────────────────────────────────────────
# Sitemaps
# ──────────────────────────────────────────────────────────────
sitemaps = {
    "static": StaticSitemap,
    "articles": ArticlesSitemap,
}

# ──────────────────────────────────────────────────────────────
# URL Patterns
# ──────────────────────────────────────────────────────────────
urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),

    # Auth
    path("account/", include("django.contrib.auth.urls")),
    path("members/", include(("members.urls", "members"), namespace="members")),

    # Product apps
    path("", include(("articles.urls", "articles"), namespace="articles")),
    path('authors/', include(('authors.urls', 'author'), namespace='author')),
    path("b/", include(("banners.urls", "banners"), namespace="banners")),
    path("help-desk/", include(("help_desk.urls", "help_desk"), namespace="help_desk")),
    path("image-generator/", include(("image_generator.urls", "image_generator"), namespace="image_generator")),
    path("staff-portal/", include(("staff_portal.urls", "staff_portal"), namespace="staff_portal")),

    path("tokenomics/", include(("tokenomics.urls", "tokenomics"), namespace="tokenomics")),
    # Tools / integrations
    path("api/", include(("api.urls", "api"))),
    path("chatgpt/", include(("chatgpt.urls", "chatgpt"), namespace="chatgpt")),
    path("prompts/", include(("prompts.urls", "prompts"), namespace="prompts")),
    path("telegram/", include(("telegram_bot.urls", "telegram_bot"), namespace="telegram_bot")),
    path("twitter/", include(("twitter_bot.urls", "twitter_bot"), namespace="twitter_bot")),
    path("ckeditor5/", include("django_ckeditor_5.urls")),

    # Sitemaps
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
]

# ──────────────────────────────────────────────────────────────
# Dev-only helpers
# ──────────────────────────────────────────────────────────────
if settings.DEBUG:
    urlpatterns += [
        path("__reload__/", include("django_browser_reload.urls")),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)









