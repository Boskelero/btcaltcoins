# authors/urls.py
from django.urls import path
from authors import views

app_name = "authors"

urlpatterns = [
    path("dashboard/", views.author_dashboard, name="dashboard"),
    path("articles/", views.author_articles_list, name="author-my-articles"),
    path("articles/create-article/", views.author_article_create, name="create-article"), 
    path("articles/new/", views.my_article_create, name="author-article-create"),         
    # Public
    path('author/<slug>/', views.view_author, name='author-page'),
]
