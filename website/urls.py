from django.contrib import admin
from django.urls import path, include 
from django.conf import settings
from django.conf.urls.static import static
# Comes from Sitemap.py
from django.urls import path
from django.contrib.sitemaps.views import sitemap
from articles.sitemaps import StaticSitemap, ArticlesSitemap #import StaticSitemap

sitemaps = {
    'static':StaticSitemap, #add StaticSitemap to the dictionary
    'articles':ArticlesSitemap #add DynamicSitemap to the dictionary
}

# why we have twice path('members/') is we need to get the auth and the other urls auth needs to be first
urlpatterns = [
    path('admin/', admin.site.urls),
    path('members/', include('django.contrib.auth.urls')),
    path('members/', include('members.urls')),
    path('ckeditor5/', include('django_ckeditor_5.urls')),
    path('sitemap.xml/', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('tokenomics/', include('tokenomics.urls')),
    path('api/', include('api.urls')),
    path('', include('articles.urls')),
]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

