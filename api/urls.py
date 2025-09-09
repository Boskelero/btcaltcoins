from django.urls import path
from . import views

app_name = "api"

urlpatterns = [
    path('receive-article', views.receive_article, name='receive_article'),
]