from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from . import views 

# General URL patterns
urlpatterns = [
    path('', views.authors_dashboard, name='authors-dashboard'),
    path('author/<slug>/', views.view_author, name='author-page'),
]
