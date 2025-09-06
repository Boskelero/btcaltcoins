from django.contrib import admin
from django.urls import path, include
from .import views

app_name = "tokenomics"


urlpatterns = [
    path('', views.tokenomics_dashboard, name='dashboard'),
] 
