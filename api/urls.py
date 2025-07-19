from django.urls import path
from . import views

urlpatterns = [
    path('receive-article/', views.receive_article, name='receive_article'),
]