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
    path("admin/", admin.site.urls),

    path("account/", include("django.contrib.auth.urls")),

    # Product apps (all have app_name)
    path("", include("articles.urls", namespace="articles")),
    path("authors/", include("authors.urls", namespace="author")),
    path("b/", include("banners.urls", namespace="banners")),
    path("help-desk/", include("help_desk.urls", namespace="help_desk")),
    path("image-generator/", include("image_generator.urls", namespace="image_generator")),
    path("staff-portal/", include("staff_portal.urls", namespace="staff_portal")),
    path("tokenomics/", include("tokenomics.urls", namespace="tokenomics")),

    # Tools / integrations
    # If these also have app_name, namespace them the same way:
    path("api/", include("api.urls", namespace="api")),
    path("chatgpt/", include("chatgpt.urls", namespace="chatgpt")),
    path("prompts/", include("prompts.urls", namespace="prompts")),
    path("telegram/", include("telegram_bot.urls", namespace="telegram_bot")),
    path("twitter/", include("twitter_bot.urls", namespace="twitter_bot")),

    path("ckeditor5/", include("django_ckeditor_5.urls")),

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









