"""API-key authentication for external Ektheto integrations."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .models import ApiClient


VALID_API_SCOPES = {
    "investigations:read",
    "investigations:write",
    "reviews:write",
    "reviews:verify",
    "models:read",
    "models:approve",
    "analysis:write",
    "metadata:read",
    "audio:write",
    "sources:read",
    "news:read",
    "market:read",
    "market:write",
    "bugs:read",
    "feedback:read",
}


def _hash_key(raw_key: str) -> str:
    settings = get_settings()
    return hashlib.sha256(f"{settings.api_key_salt}:{raw_key}".encode("utf-8")).hexdigest()


def create_api_client(db: Session, name: str, scopes: list[str], created_by: str) -> tuple[ApiClient, str]:
    unknown = set(scopes) - VALID_API_SCOPES
    if unknown:
        raise ValueError(f"Unknown API scopes: {', '.join(sorted(unknown))}")
    if not name.strip():
        raise ValueError("Integration name is required")
    raw_key = f"ekt_{secrets.token_urlsafe(32)}"
    record = ApiClient(
        name=name,
        key_prefix=raw_key[:16],
        key_hash=_hash_key(raw_key),
        scopes=",".join(sorted(set(scopes))),
        created_by=created_by,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record, raw_key


def require_api_key(request: Request, db: Session = Depends(get_db)) -> ApiClient | None:
    settings = get_settings()
    raw_key = request.headers.get("x-api-key", "")
    authorization = request.headers.get("authorization", "")
    if not raw_key and authorization.lower().startswith("bearer "):
        raw_key = authorization[7:].strip()
    if not raw_key:
        # Keep keyless public app routes available in production. Protected
        # routes enforce API_AUTH_REQUIRED in require_scope, while partner
        # routes always require a scoped key through require_client_scope.
        return None
    client = db.scalar(select(ApiClient).where(ApiClient.key_hash == _hash_key(raw_key)))
    if not client or not client.active:
        raise HTTPException(status_code=401, detail="invalid_api_key")
    client.last_used_at = datetime.now(UTC)
    db.commit()
    return client


def require_scope(scope: str):
    def dependency(client: ApiClient | None = Depends(require_api_key)) -> ApiClient | None:
        if client is None and get_settings().api_auth_required:
            raise HTTPException(status_code=401, detail="api_key_required")
        if client and scope not in set(client.scopes.split(",")):
            raise HTTPException(status_code=403, detail="insufficient_scope")
        return client

    return dependency


def require_client_scope(scope: str):
    """Required-scope dependency for the partner API, even in local development."""
    def dependency(client: ApiClient | None = Depends(require_api_key)) -> ApiClient:
        if client is None:
            raise HTTPException(status_code=401, detail="api_key_required")
        if scope not in set(filter(None, client.scopes.split(","))):
            raise HTTPException(status_code=403, detail="insufficient_scope")
        return client

    return dependency
