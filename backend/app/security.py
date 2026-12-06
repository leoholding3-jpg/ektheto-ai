"""Application-level encryption for sensitive database text fields.

The Fernet key must be supplied separately from the database and backed up
securely. Losing it makes encrypted values unrecoverable.
"""

from __future__ import annotations

from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

ENCRYPTED_PREFIX = "enc:v1:"


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    from .config import get_settings

    key = get_settings().data_encryption_key.strip()
    if not key:
        raise RuntimeError("DATA_ENCRYPTION_KEY must be configured before storing sensitive records")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise RuntimeError("DATA_ENCRYPTION_KEY must be a valid Fernet key") from exc


def require_encryption_key() -> None:
    """Fail clearly before serving stored investigation text without its key."""
    try:
        _fernet()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="encrypted_storage_not_configured") from exc


def encrypt_text(value: str | None) -> str | None:
    if value is None:
        return None
    if value.startswith(ENCRYPTED_PREFIX):
        decrypt_text(value)  # validate that ciphertext uses the configured key
        return value
    token = _fernet().encrypt(value.encode("utf-8")).decode("ascii")
    return ENCRYPTED_PREFIX + token


def decrypt_text(value: str | None) -> str | None:
    if value is None or not value.startswith(ENCRYPTED_PREFIX):
        # Plaintext rows are legacy data and remain readable until migrated.
        return value
    try:
        return _fernet().decrypt(value[len(ENCRYPTED_PREFIX):].encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeEncodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("Cannot decrypt stored data; check DATA_ENCRYPTION_KEY") from exc


class EncryptedText(TypeDecorator[str]):
    """Encrypt values at SQL bind time and decrypt them after database reads."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect) -> str | None:
        return encrypt_text(value)

    def process_result_value(self, value: str | None, dialect) -> str | None:
        return decrypt_text(value)
