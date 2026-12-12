"""
Root URL configuration for PrepWise AI.
"""
from django.contrib import admin
from django.urls import include, path
from interviews.views import landing_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", landing_view, name="landing"),
    path("accounts/", include("accounts.urls")),
    path("", include("interviews.urls")),
]
