from django.urls import path
from . import views

app_name = "staff_portal"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    # All Authors
    path("articles/", views.articles_list, name="articles"),

    # Authors
    path("authors/", views.authors_list, name="authors"),
    path("authors/<int:pk>/card/", views.author_card, name="author-card"),

    # Users
    path("users/", views.users_list, name="users"),
    path("users/<int:pk>/card/", views.user_card, name="user-card"),
    path("users/<int:pk>/toggle-staff/", views.toggle_staff, name="toggle-staff"),
]
