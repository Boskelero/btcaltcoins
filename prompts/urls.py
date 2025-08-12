from django.urls import path
from . import views

app_name = "prompts"

urlpatterns = [
    path("", views.prompt_dashboard, name="dashboard"),
    path("base-template/<int:pk>/", views.display_base_template, name="display_base_template"),
    path("base-template/<int:pk>/edit/", views.edit_base_template, name="edit_base_template"),
    path("base-template/<int:pk>/delete/", views.delete_base_template, name="delete_base_template"),
]
