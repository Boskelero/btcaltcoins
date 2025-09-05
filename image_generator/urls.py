# image_generator/urls.py
from django.urls import path
from . import views

app_name = "image_generator"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("feature-panel/", views.image_generator_feature_panel, name="feature_panel"),
    path("generate/", views.generate_view, name="generate"),

    # Styles split-panel
    path("styles/panel/", views.ImageStyleListPartial.as_view(), name="styles_panel"),
    path("styles/add/", views.ImageStyleCreatePartial.as_view(), name="style_add_partial"),
    path("styles/<int:pk>/edit/", views.ImageStyleUpdatePartial.as_view(), name="style_edit_partial"),
    path("styles/<int:pk>/delete/", views.style_delete_view, name="style_delete"),
]
