from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from . import views 

app_name = "authors"

urlpatterns = [
    # Private (logged-in author area)
    path('dashboard/', views.AuthorDashboardView.as_view(), name='dashboard'),
    path('my-articles/', views.MyArticleListView.as_view(), name='author-my-articles'),
    path('my-articles/new/', views.MyArticleCreateView.as_view(), name='author-article-create'),
    path('my-articles/<int:pk>/edit/', views.MyArticleUpdateView.as_view(), name='author-article-edit'),

    # Public
    path('author/<slug>/', views.view_author, name='author-page'),
]