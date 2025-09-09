from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from . import views 

app_name = "articles"

urlpatterns = [
   path("", views.home_page, name="home_page"),
    path("search/", views.search_articles, name="search_articles"),
    path("categories/", views.view_categories, name="categories"),

    # single category (kept as-is)
    path("category/<path:categoryValue>/", views.view_category, name="category"),

    path("article/<slug>/", views.article_page, name="article_page"),
    path("article/<slug:slug>/preview/", views.preview_article, name="preview_article"),
    path("subscribe/", views.subscribe_email, name="subscribe_email"),
    path("newsletter/", views.subscribe_to_newslettter, name="newsletter-page"),
    path("set-theme/<str:theme>/", views.set_theme, name="set_theme"),
    path("tag/<slug:tag_value>/", views.view_tag, name="tag"),
    path("featured/", views.view_featured, name="view_featured"),
]

# Static pages (policies)
static_pages = [
    path('advertise/', views.static_page, {'template_name': 'static_pages/advertise.html'}, name='advertise'),
    path('about-us/', views.static_page, {'template_name': 'static_pages/about-us.html'}, name='about-us'),
    path('privacy-policy/', views.static_page, {'template_name': 'static_pages/disclaimers/privacy-policy.html'}, name='privacy-policy'),
    path('editorial-policy/', views.static_page, {'template_name': 'static_pages/disclaimers/editorial-policy.html'}, name='editorial-policy'),
    path('terms-and-conditions/', views.static_page, {'template_name': 'static_pages/disclaimers/terms-and-conditions.html'}, name='terms-and-conditions'),
]

# Robots.txt
robots_txt = [
    path("robots.txt", TemplateView.as_view(template_name="robots.txt", content_type="text/plain")),
]

# Combine all URL patterns
urlpatterns += static_pages + robots_txt
