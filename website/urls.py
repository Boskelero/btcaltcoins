from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from articles.sitemaps import StaticSitemap, ArticlesSitemap

sitemaps = {'static': StaticSitemap, 'articles': ArticlesSitemap}

urlpatterns = [
    path('admin/', admin.site.urls),

    # Built-in auth (login/logout/password reset)
    path('account/', include('django.contrib.auth.urls')),  # /account/login/
    path('members/', include(('members.urls', 'members'), namespace='members')),

    # namespaced includes
    path('telegram/', include(('telegram_bot.urls', 'telegram'), namespace='telegram')),
    path('twitter/', include(('twitter_bot.urls', 'twitter'), namespace='twitter')),
    path('chatgpt/', include(('chatgpt.urls', 'chatgpt'), namespace='chatgpt')),
    path('prompts/', include(('prompts.urls', 'prompts'), namespace='prompts')),
    path("staff-portal/", include("staff_portal.urls", namespace="staff_portal")),
    path("help-desk/", include("help_desk.urls", namespace="help_desk")),
    path("image-generator/", include("image_generator.urls", namespace="image_generator")),

    
    # Authors: public pages + private dashboard
    path('authors/', include(('authors.urls', 'author'), namespace='author')),
    path("b/", include("banners.urls", namespace="banners")),
    # Other apps
    path('ckeditor5/', include('django_ckeditor_5.urls')),
    path('tokenomics/', include('tokenomics.urls')),
    path('api/', include('api.urls')),
    path('', include(('articles.urls', 'articles'), namespace='articles')),
    
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps},
         name='django.contrib.sitemaps.views.sitemap'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Live reload during development
if settings.DEBUG:
    urlpatterns += [path("__reload__/", include("django_browser_reload.urls"))]
