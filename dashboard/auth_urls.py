"""Authentication URL routes."""
from django.urls import path
from django.contrib.auth import views as auth_views
from . import auth_views as custom_auth

urlpatterns = [
    path('login/', custom_auth.login_view, name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', custom_auth.register_view, name='register'),
]
