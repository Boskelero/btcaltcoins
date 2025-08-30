from django.urls import path
from . import views

app_name = "image_generator"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("feature-panel/", views.image_generator_feature_panel, name="feature_panel"),
    path("generate/", views.generate_view, name="generate"),  # ← make sure this exists
]
