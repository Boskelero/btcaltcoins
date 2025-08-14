# chatgpt/urls.py
from django.urls import path
from . import views

app_name = "chatgpt"

urlpatterns = [
    path("dashboard/", views.chatgpt_dashboard, name="dashboard"),
    path("generate-article/", views.generate_article_view, name="generate-article"),
    path("save-article/", views.save_article_view, name="save-article"),
]
