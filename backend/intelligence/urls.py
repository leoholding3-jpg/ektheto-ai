from django.urls import path

from . import views

app_name = "intelligence"
urlpatterns = [
    path("briefs/latest", views.latest_brief, name="latest-brief"),
    path("briefs/generate", views.generate_brief, name="generate-brief"),
    path("facts", views.facts, name="facts"),
]
