"""Rackmap URL configuration."""
from django.contrib import admin
from django.urls import include, path

from inventory.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health", health.health, name="health"),
    path("", include("inventory.urls")),
]
