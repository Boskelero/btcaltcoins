# telegram/urls.py
from django.urls import path
from . import views

app_name = "telegram"

urlpatterns = [
    # ───────────── Dashboard ─────────────
    path("dashboard/", views.dashboard, name="dashboard"),

    # ───────────── Bot: full page + partials ─────────────
    path("bot/<int:bot_id>/", views.get_telegram_bot_details, name="get-telegram-bot-details"),
    path("bot/<int:bot_id>/feature-panel/", views.bot_feature_panel, name="bot_feature_panel"),
    path("bot/<int:bot_id>/details-panel/", views.bot_details_panel, name="bot_details_panel"),
    path("bot/<int:bot_id>/messages/", views.paginated_message_list, name="paginated_message_list"),

    # ───────────── Prompts (Telegram) ─────────────
    path("prompts/base/", views.base_prompts_list, name="base_prompts"),
    path("prompts/<int:pk>/edit/", views.base_prompt_edit, name="base_prompt_edit"),

    # ───────────── Messaging ─────────────
    path("bot/<int:bot_id>/send/", views.publish_message_view, name="publish_message"),
    path("message/<int:msg_id>/delete/", views.delete_message_view, name="delete_message"),

    # ───────────── Generate AI Message ─────────────
    path("bot/<int:bot_id>/generate-ai-message/", views.generate_ai_message, name="generate_ai_message"),

]
