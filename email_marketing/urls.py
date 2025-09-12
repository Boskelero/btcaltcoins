# email_marketing/urls.py
from django.urls import path
from . import views

app_name = "email_marketing"

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("feature-panel/", views.feature_panel, name="feature_panel"),
    path("subscribers/", views.paginated_subscriber_list, name="subscribers"),
    path("subscribers/export/", views.export_subscribers, name="export_subscribers"),
    path("unsubscribe/<str:token>/", views.unsubscribe, name="unsubscribe"),
    path("subscribe/", views.subscribe, name="subscribe"),  # (public)
]
