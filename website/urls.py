from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap

from articles.sitemaps import StaticSitemap, ArticlesSitemap

# Sitemaps dictionary
sitemaps = {
    'static': StaticSitemap,
    'articles': ArticlesSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),

    # Authentication first, then custom members URLs
    path('members/', include('django.contrib.auth.urls')),
    path('members/', include('members.urls')),

    # CKEditor 5
    path('ckeditor5/', include('django_ckeditor_5.urls')),

    # Sitemaps
    path('sitemap.xml/', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),

    # Custom app routes
    path('authors/', include('authors.urls')),
    path('tokenomics/', include('tokenomics.urls')),
    path('api/', include('api.urls')),
    path('', include('articles.urls')),
]

# Serve media files in development
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Live reload during development
if settings.DEBUG:
    urlpatterns += [path("__reload__/", include("django_browser_reload.urls"))]
