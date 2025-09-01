from django.urls import path
from . import views

app_name = "banners"

urlpatterns = [
    # click tracking
    path("click/<int:banner_id>/", views.click_redirect, name="click"),
    path("dashboard/", views.dashboard, name="dashboard"),
    # HTMX endpoints
    path("dashboard/feature-panel/", views.feature_panel, name="feature_panel"),
    path("dashboard/list/", views.banner_list, name="banner_list"),
]
