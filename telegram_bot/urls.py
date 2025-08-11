from django.urls import path
from . import views

app_name = "telegram"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("bot-list/", views.paginated_bot_list, name="paginated_telegram_bot_list"),
]
