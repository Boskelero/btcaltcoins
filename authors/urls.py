# authors/urls.py
from django.urls import path
from authors import views

app_name = "authors"

urlpatterns = [
    path("dashboard/", views.author_dashboard, name="dashboard"),
    path("articles/", views.author_articles_list, name="author-my-articles"),
    
    path("articles/create-article/", views.author_article_create, name="create-article"),
    path("articles/check-slug/", views.check_slug, name="check_slug"),
    path("articles/<int:pk>/edit/", views.author_article_edit, name="edit-article"),
    path("articles/<int:pk>/delete/", views.delete_article, name="delete_article"),

    # Edit author profile:
    path("profile/edit/", views.author_edit, name="edit-author"),             
    path("profile/<int:pk>/edit/", views.author_edit, name="edit-author-pk"),  

    path("generate-ai-image/", views.generate_ai_image, name="generate_ai_image"),
     
    # Public
    path("author/<slug:slug>/", views.view_author, name="author-page"),
    
]
