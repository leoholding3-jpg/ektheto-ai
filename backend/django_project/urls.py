from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def root(_request):
    return JsonResponse({"app": "EKTHETO", "framework": "Django", "service": "intelligence-api", "version": "v1"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/intelligence/v1/", include("backend.intelligence.urls")),
    path("django-health/", root),
]
