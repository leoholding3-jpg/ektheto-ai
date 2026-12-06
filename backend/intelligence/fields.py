"""Encrypted Django text field compatible with EKTHETO's existing Fernet key."""

from django.conf import settings
from django.db import models

from backend.app.security import decrypt_text, encrypt_text


class EncryptedTextField(models.TextField):
    description = "Text encrypted with the EKTHETO DATA_ENCRYPTION_KEY"

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value is None or value.startswith("enc:v1:"):
            return value
        if not settings.DATA_ENCRYPTION_KEY:
            raise RuntimeError("DATA_ENCRYPTION_KEY must be configured before storing intelligence text")
        return encrypt_text(value)

    def from_db_value(self, value, expression, connection):
        if value is None:
            return value
        return decrypt_text(value)

    def to_python(self, value):
        if value is None or not isinstance(value, str) or not value.startswith("enc:v1:"):
            return value
        return decrypt_text(value)
