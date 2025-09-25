# core/views.py
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy

class BTCALoginView(LoginView):
    template_name = "account/login.html"
    redirect_authenticated_user = False 
    def get_success_url(self):
        return reverse_lazy("author:dashboard")
