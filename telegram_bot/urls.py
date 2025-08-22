# telegram/urls.py
from django.urls import path
from . import views

app_name = "telegram"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("bot/<int:bot_id>/", views.get_telegram_bot_details, name="get_telegram_bot_details"),

    # Base prompts
    path("prompts/base/", views.base_prompts_list, name="base_prompts"),
    path("prompts/base/<int:pk>/edit/", views.base_prompt_edit, name="base_prompt_edit"),
]
