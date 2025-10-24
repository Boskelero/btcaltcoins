# api/urls.py
from django.urls import path, re_path
from . import views

app_name = "api"

urlpatterns = [
    # accept both /api/receive-article and /api/receive-article/
    re_path(r"^receive-article/?$", views.receive_article, name="receive_article"),
]
