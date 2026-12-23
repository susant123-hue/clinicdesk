from django.urls import path

from clinic.views import healthz

urlpatterns = [
    path("healthz/", healthz, name="healthz"),
]
