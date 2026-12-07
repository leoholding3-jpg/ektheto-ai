from __future__ import annotations

import hashlib
import re
import uuid
from datetime import timedelta
from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .fields import EncryptedTextField


def _uuid():
    return uuid.uuid4()


def canonical_fingerprint(title: str, source_url: str, published_at) -> str:
    """Stable exact deduplication key; semantic similarity is handled separately."""
    normalized_title = re.sub(r"\W+", " ", title.casefold(), flags=re.UNICODE).strip()
    day = published_at.date().isoformat() if published_at else "unknown-date"
    raw = f"{normalized_title}|{source_url.casefold().strip()}|{day}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class MarketSource(models.Model):
    id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    name = models.CharField(max_length=200)
    domain = models.CharField(max_length=253, unique=True)
    provider = models.CharField(max_length=60, blank=True)
    source_type = models.CharField(max_length=40, default="news")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["domain"]

    def __str__(self):
        return f"{self.name} ({self.domain})"


class MarketFact(models.Model):
    class Category(models.TextChoices):
        CAPITAL = "capital", "Movimentos de capital"
        CUSTOMERS = "customers", "Dores de clientes"
        TECHNOLOGY = "technology", "Avanços técnicos"
        REGULATION = "regulation", "Regulação e mercado"
        SECURITY = "security", "Segurança"
        OTHER = "other", "Outro"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendente de análise"
        SIGNAL = "signal", "Sinal candidato"
        NOISE = "noise", "Ruído candidato"
        REVIEW = "review", "Revisão humana"

    id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    source = models.ForeignKey(MarketSource, on_delete=models.PROTECT, related_name="facts")
    title = EncryptedTextField(max_length=800)
    atomic_summary = EncryptedTextField(max_length=1800)
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.OTHER)
    source_url = EncryptedTextField(max_length=2048)
    source_url_hash = models.CharField(max_length=64, db_index=True)
    fingerprint = models.CharField(max_length=64, unique=True)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    observed_at = models.DateTimeField(default=timezone.now, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    evidence_basis = models.CharField(max_length=32, default="headline_only")
    confidence = models.DecimalField(max_digits=4, decimal_places=3, null=True, blank=True)
    limitations = EncryptedTextField(max_length=1000, blank=True)
    embedding_ref = models.CharField(max_length=256, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-observed_at"]
        indexes = [models.Index(fields=["category", "observed_at"]), models.Index(fields=["status", "expires_at"])]

    def clean(self):
        words = len((self.atomic_summary or "").split())
        if words > 150:
            raise ValidationError({"atomic_summary": "O resumo atómico deve ter no máximo 150 palavras."})
        parsed = urlparse(self.source_url or "")
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValidationError({"source_url": "A fonte deve usar HTTPS."})

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = (self.observed_at or timezone.now()) + timedelta(days=60)
        if self.source_url and not self.source_url_hash:
            self.source_url_hash = hashlib.sha256(self.source_url.encode("utf-8")).hexdigest()
        if self.title and self.source_url and not self.fingerprint:
            self.fingerprint = canonical_fingerprint(self.title, self.source_url, self.published_at)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.category}: {self.title[:80]}"


class DailyBrief(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Rascunho"
        PUBLISHED = "published", "Publicado"
        FAILED = "failed", "Falhou"

    id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    briefing_date = models.DateField(unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT, db_index=True)
    critical_alert = EncryptedTextField(max_length=2000, blank=True)
    # Text JSON keeps the optional intelligence module compatible with SQLite
    # on low-cost deployments while preserving structured API responses.
    market_signals = models.TextField(default="[]")
    actionable_opportunity = models.TextField(default="{}")
    limitations = EncryptedTextField(max_length=1200, blank=True)
    generation_model = models.CharField(max_length=120, blank=True)
    source_count = models.PositiveIntegerField(default=0)
    fact_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    facts = models.ManyToManyField(MarketFact, through="BriefFact", related_name="briefings")

    class Meta:
        ordering = ["-briefing_date"]

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(days=60)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Briefing EKTHETO — {self.briefing_date}"


class BriefFact(models.Model):
    id = models.UUIDField(primary_key=True, default=_uuid, editable=False)
    briefing = models.ForeignKey(DailyBrief, on_delete=models.CASCADE)
    fact = models.ForeignKey(MarketFact, on_delete=models.PROTECT)
    strategic_implication = EncryptedTextField(max_length=1200, blank=True)
    action_under_48h = EncryptedTextField(max_length=1000, blank=True)
    relevance = models.DecimalField(max_digits=4, decimal_places=3, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["briefing", "fact"], name="uniq_brief_fact")]
