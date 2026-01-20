"""
Views for users app.
"""
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import CreateView
from django.urls import reverse_lazy
from .forms import UserRegistrationForm


class UserLoginView(LoginView):
    """
    User login view.
    """
    template_name = 'registration/login.html'
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    """
    User logout view.
    """
    pass


class UserRegistrationView(CreateView):
    """
    User registration view.
    """
    form_class = UserRegistrationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('my-documents')
    
    def dispatch(self, *args, **kwargs):
        # Redirect authenticated users
        if self.request.user.is_authenticated:
            return redirect('my-documents')
        return super().dispatch(*args, **kwargs)
    
    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response
