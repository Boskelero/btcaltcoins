from django.urls import path
from . import views

app_name = "chatgpt"

urlpatterns = [
    path("", views.chatgpt_dashboard, name="dashboard"),
    path("articles/", views.paginated_article_list, name="paginated_article_list"),
    path("feature-panel/", views.chatgpt_feature_panel, name="feature_panel"),
    path("generate/", views.generate_article_view, name="generate_article"),
    path("save/", views.save_article_view, name="save_article"),
]
