"""Authenticate against the existing EKTHETO partner key table."""

import hashlib

from django.conf import settings
from django.http import JsonResponse
from django.db import connection


def require_market_scope(request, scope: str):
    raw_key = request.headers.get("X-API-Key", "")
    authorization = request.headers.get("Authorization", "")
    if not raw_key and authorization.lower().startswith("bearer "):
        raw_key = authorization[7:].strip()
    if not raw_key:
        return JsonResponse({"detail": "api_key_required"}, status=401)
    if not settings.API_KEY_SALT or settings.API_KEY_SALT == "local-development-only":
        return JsonResponse({"detail": "api_key_salt_not_configured"}, status=503)
    digest = hashlib.sha256(f"{settings.API_KEY_SALT}:{raw_key}".encode("utf-8")).hexdigest()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT scopes, active FROM api_clients WHERE key_hash = %s", [digest])
            row = cursor.fetchone()
    except Exception:
        return JsonResponse({"detail": "api_credentials_unavailable"}, status=503)
    if not row or not row[1]:
        return JsonResponse({"detail": "invalid_api_key"}, status=401)
    scopes = set(filter(None, row[0].split(",")))
    if scope not in scopes:
        return JsonResponse({"detail": "insufficient_scope"}, status=403)
    return None
