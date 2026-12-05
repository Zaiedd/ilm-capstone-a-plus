"""URL routing for the Ilm platform."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("catalog.urls")),
    path("", include("accounts.urls")),
]

handler404 = "config.views.not_found"
