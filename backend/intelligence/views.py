from datetime import timedelta
from urllib.parse import urlparse

from django.http import JsonResponse
import json

from django.utils import timezone
from django.views.decorators.http import require_GET

from .auth import require_market_scope
from .models import DailyBrief, MarketFact


def _date(value):
    return value.isoformat() if value else None


@require_GET
def latest_brief(request):
    denied = require_market_scope(request, "market:read")
    if denied:
        return denied
    brief = DailyBrief.objects.filter(status=DailyBrief.Status.PUBLISHED, expires_at__gt=timezone.now()).first()
    if not brief:
        return JsonResponse({"detail": "brief_not_available", "status": "not_generated"}, status=404)
    return JsonResponse({
        "id": str(brief.id),
        "data": brief.briefing_date.isoformat(),
        "alerta_critico": brief.critical_alert,
        "sinais_de_mercado": json.loads(brief.market_signals or "[]"),
        "oportunidade_acionavel": json.loads(brief.actionable_opportunity or "{}"),
        "limitacoes": brief.limitations,
        "modelo": brief.generation_model,
        "fontes": brief.source_count,
        "factos": brief.fact_count,
        "expira_em": _date(brief.expires_at),
    })


@require_GET
def facts(request):
    denied = require_market_scope(request, "market:read")
    if denied:
        return denied
    cutoff = timezone.now() - timedelta(days=30)
    rows = MarketFact.objects.filter(observed_at__gte=cutoff, expires_at__gt=timezone.now()).select_related("source")[:200]
    result = []
    for row in rows:
        parsed = urlparse(row.source_url)
        safe_url = f"https://{parsed.hostname}{parsed.path}" if parsed.hostname else ""
        result.append({
            "id": str(row.id),
            "titulo": row.title,
            "categoria": row.category,
            "resumo_atomico": row.atomic_summary,
            "estado": row.status,
            "base_evidencia": row.evidence_basis,
            "confianca": float(row.confidence) if row.confidence is not None else None,
            "fonte": {"nome": row.source.name, "dominio": row.source.domain, "url": safe_url},
            "data_publicacao": _date(row.published_at),
            "observado_em": _date(row.observed_at),
            "data_expiracao": _date(row.expires_at),
            "limitacoes": row.limitations,
        })
    return JsonResponse({"factos": result})


def generate_brief(request):
    if request.method != "POST":
        return JsonResponse({"detail": "method_not_allowed"}, status=405)
    denied = require_market_scope(request, "market:write")
    if denied:
        return denied
    return JsonResponse({
        "detail": "generation_requires_configured_news_ingestion_and_ai",
        "next_step": "Run python manage.py build_daily_brief after configuring the provider keys.",
    }, status=503)
