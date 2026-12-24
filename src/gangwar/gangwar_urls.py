"""Root URL configuration for the Gangwar MUD project."""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("game.urls", namespace="game")),
]
