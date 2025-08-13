from django.contrib import admin
from django.urls import path, include
from .import views

# I need this
# members/login
# members/dashboard

app_name = 'memebers'
urlpatterns = [
    path('login', views.login_user, name='login'),
    path('logout', views.logout_user, name='logout'),
    path('user-dashboard', views.user_dashboard, name='user-dashboard'),
    path('add-article', views.add_article, name='add-article'),
    path('edit-article-<int:article_id>/', views.edit_article, name='edit-article'),
    path('delete-article/<int:article_id>/', views.delete_article, name='delete-article'),
] 
