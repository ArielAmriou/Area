from django.urls import path
from . import views

urlpatterns = [
    path("health", views.health),
    path("login", views.login),
    path("me", views.me),
    path("fetch", views.fetch),
]