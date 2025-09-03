from django.urls import path
from . import views

app_name = "help_desk"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("feature-panel/", views.help_desk_feature_panel, name="feature_panel"),

    # Articles
    path("articles/new/", views.article_create, name="article_create"),
    path("articles/<int:pk>/edit/", views.article_edit, name="article_edit"),
    path("articles/<int:pk>/delete/", views.article_delete, name="article_delete"),
    path("articles/cards/", views.article_cards, name="article_cards"),
    path("articles/<slug:slug>/", views.article_detail, name="article_detail"),
    path("articles/", views.article_list, name="article_list"),
    # Topics (HTMX)
    path("topics/new/", views.topic_new, name="topic_new"),
    path("topics/grid/", views.topics_grid, name="topics_grid"),
    path("topics/<int:pk>/edit/", views.topic_edit, name="topic_edit"),
    path("topics/<int:pk>/delete/", views.topic_delete, name="topic_delete"),

    path("search/", views.search, name="search"),
]
