from django.urls import path
from . import views

app_name = "twitter"
urlpatterns = [
    path("dashboard/", views.twitter_dashboard, name="dashboard"),
    path("bot-list/", views.paginated_bot_list, name="paginated_twitter_bot_list"),
]
