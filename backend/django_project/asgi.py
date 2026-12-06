"""Django is the main ASGI entrypoint; FastAPI routes remain during migration."""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.django_project.settings")

from django.core.asgi import get_asgi_application

django_app = get_asgi_application()

from backend.app.main import app as legacy_app


async def application(scope, receive, send):
    if scope["type"] == "lifespan":
        await legacy_app(scope, receive, send)
        return
    path = scope.get("path", "")
    if path == "/admin" or path.startswith("/admin/") or path == "/api/intelligence/v1" or path.startswith("/api/intelligence/v1/") or path == "/django-health/":
        await django_app(scope, receive, send)
        return
    await legacy_app(scope, receive, send)
