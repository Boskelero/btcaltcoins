from django.contrib import admin
from django.urls import path, include
from .import views


#  path '' looks like this: http://localhost:8000/tokenomics/

urlpatterns = [
    path('', views.tokenomics_dashboard, name='tokenomics-dashboard'),
] 
