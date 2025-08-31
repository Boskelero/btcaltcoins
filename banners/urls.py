from django.urls import path
from .views import click_redirect

app_name = "banners"

urlpatterns = [
    path("click/<int:banner_id>/", click_redirect, name="click"),
]
