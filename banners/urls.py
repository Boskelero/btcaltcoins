# apps/banners/urls.py
from django.urls import path
from . import views

app_name = "banners"

urlpatterns = [
    # click tracking
    path("click/<int:banner_id>/", views.click_redirect, name="click"),

    # dashboard shell
    path("dashboard/", views.dashboard, name="dashboard"),

    # HTMX: KPI panel + list
    path("dashboard/feature-panel/", views.feature_panel, name="feature_panel"),
    path("dashboard/list/", views.banner_list, name="banner_list"),

    # Create
    path("dashboard/create/", views.create_banner, name="create_banner"),

    # Edit/Delete
    path("dashboard/<int:pk>/edit/", views.edit_banner, name="edit_banner"),
    path("dashboard/<int:pk>/delete/", views.delete_banner, name="delete_banner"),
]
