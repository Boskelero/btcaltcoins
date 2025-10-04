# core/urls.py
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from .views import BTCALoginView
from django.contrib.auth.views import LogoutView
from website import tasks_views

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
    # Auth
    path("account/login/", BTCALoginView.as_view(), name="login"),
    path("account/logout/", LogoutView.as_view(), name="logout"),

    path("account/", include("django.contrib.auth.urls")),

    path("", include("articles.urls", namespace="articles")),
    path("authors/", include("authors.urls", namespace="author")),
    path("b/", include("banners.urls", namespace="banners")),
    path("tokenomics/", include("tokenomics.urls", namespace="tokenomics")),
    

    path("api/", include("api.urls", namespace="api")),
    path("chatgpt/", include("chatgpt.urls", namespace="chatgpt")),
    path("help-desk/", include("help_desk.urls", namespace="help_desk")),
    path("prompts/", include("prompts.urls", namespace="prompts")),
    path("telegram/", include("telegram_bot.urls", namespace="telegram_bot")),
    path("twitter/", include("twitter_bot.urls", namespace="twitter_bot")),
    path("email-marketing/", include("email_marketing.urls", namespace="email_marketing")),
    path("image-generator/", include("image_generator.urls", namespace="image_generator")),
    path("staff-portal/", include("staff_portal.urls", namespace="staff_portal")),
    path("ckeditor5/", include("django_ckeditor_5.urls")),
    path("tasks/publish", tasks_views.publish_articles, name="tasks_publish"),
    path("tasks/unpin", tasks_views.unpin_expired, name="tasks_unpin"),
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









