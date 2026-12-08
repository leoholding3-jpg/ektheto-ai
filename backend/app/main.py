import asyncio
import copy
import contextlib
import io
import json
import logging
import os
import shutil
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from PIL import Image

from .analyzer import (
    MAX_IMAGE_PIXELS,
    MAX_IMAGE_BYTES,
    AnalysisError,
    analyze_image,
    classify_score,
    extract_image_metadata,
    validate_image,
)
from .auth import require_client_scope, require_scope
from .config import get_settings
from .gemini import (
    MAX_AUDIO_BYTES,
    GeminiServiceError,
    analyze_image_with_gemini,
    analyze_news_headlines_with_gemini,
    detect_audio_mime,
)
from .image_sources import ImageSourceError, search_commons_images
from .media_deepfake import MediaDeepfakeError, analyze_image_url, analyze_speech_deepfake, analyze_video_deepfake, fetch_public_image, validate_public_image_url
from .local_media import analyze_audio_local, analyze_image_local, analyze_video_local, local_model_status
from .media_validation import validate_media_file
from .news import NEWS_TOOLS_SCHEMA, NewsServiceError, execute_news_tool, pesquisar_noticias_na_hora, summarize_headlines_without_model, diagnosticar_fontes, news_sources_status
from .openai_client import analyze_audio_with_openai, analyze_news_headlines_with_openai
from .provenance import inspect_image_provenance
from .site_links import SiteLinkError, inspect_site_link
from .security import require_encryption_key
from .bug_registry import record_bug, bug_registry_middleware, recent_bugs
from .database import create_database, get_db, get_engine
from .models import Evidence, Investigation, ModelVersion, Review, UserFeedback
from .neural import maybe_train_candidate
from .schemas import (
    EvidenceCreate,
    ImageInvestigationSourcesRequest,
    InvestigationCreate,
    ModelApproval,
    NewsInsightRequest,
    NewsSearchRequest,
    NewsToolInvocation,
    ReviewCreate,
    UserFeedbackCreate,
)

settings = get_settings()
ROOT_DIR = Path(__file__).resolve().parents[2]
MAX_VIDEO_BYTES = 25 * 1024 * 1024
MEDIA_EXTENSIONS = {
    "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/mpeg": ".mp3",
    "audio/aac": ".aac", "audio/ogg": ".ogg", "audio/mp4": ".m4a",
    "video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm",
    "video/x-msvideo": ".avi",
}
MEDIA_TEMP_DIR = ROOT_DIR / ".media-tmp"
MEDIA_TEMP_DIR.mkdir(exist_ok=True)
FRONTEND_DIR = ROOT_DIR / "frontend"

logger = logging.getLogger("ektheto.app")
_NEWS_INSIGHT_CACHE: dict[str, tuple[float, dict]] = {}
_NEWS_DIAGNOSTIC_CACHE: tuple[float, dict] | None = None
_NEWS_DIAGNOSTIC_LOCK = asyncio.Lock()


@contextlib.asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        create_database()
    except Exception:
        # Image analysis and news search do not need the database. Report the
        # failure without preventing the service from starting.
        logger.exception("database_initialization_failed")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
)


def _request_id(request: Request) -> str:
    return (
        request.headers.get("x-request-id")
        or getattr(request.state, "request_id", None)
        or str(uuid.uuid4())
    )


def _local_runtime_available(*modules: str) -> bool:
    from importlib.util import find_spec
    return all(find_spec(module) is not None for module in modules)


def _local_media_capabilities() -> dict[str, bool]:
    """Report local detector readiness without loading or downloading models."""
    image_runtime = _local_runtime_available("onnxruntime")
    audio_runtime = _local_runtime_available("onnxruntime", "soundfile", "librosa")
    model_status = local_model_status()
    return {
        "image_runtime": image_runtime,
        "image_model_cached": model_status["image_model_cached"],
        "audio_runtime": audio_runtime,
        "audio_model_cached": model_status["audio_model_cached"],
        "ffmpeg": shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None,
    }


@app.middleware("http")
async def bug_middleware(request: Request, call_next):
    return await bug_registry_middleware(request, call_next)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = jsonable_encoder(exc.errors())
    log_errors = [
        {key: value for key, value in error.items() if key not in {"input", "ctx"}}
        for error in errors
    ]
    request_id = (
        request.headers.get("x-request-id")
        or getattr(request.state, "request_id", None)
        or str(uuid.uuid4())
    )
    await record_bug(
        method=request.method,
        path=request.url.path,
        status=422,
        detail={"errors": log_errors},
        exception_type="RequestValidationError",
        request_id=request_id,
    )
    request.state.bug_recorded = True
    return JSONResponse(
        status_code=422,
        content={"detail": errors, "request_id": request_id},
    )


@app.get("/api/health")
async def health():
    database_status = "ok"
    try:
        def check_database():
            with get_engine().connect() as connection:
                connection.execute(text("SELECT 1"))
        await asyncio.to_thread(check_database)
    except Exception:
        database_status = "unavailable"
    local_capabilities = _local_media_capabilities()
    return {
        "status": "ok" if database_status == "ok" else "degraded",
        "environment": settings.environment,
        "image_analysis_configured": bool(
            settings.sightengine_user and settings.sightengine_secret
        ),
        "sightengine_configured": bool(settings.sightengine_user and settings.sightengine_secret),
        "local_media_mode": settings.local_media_mode,
        "local_image_detector": "available" if local_capabilities["image_runtime"] else "missing_dependency",
        "local_image_model_cached": local_capabilities["image_model_cached"],
        "local_image_model": "Detectra v1 experimental",
        "local_audio_detector": "available" if local_capabilities["audio_runtime"] else "missing_dependency",
        "local_audio_model_cached": local_capabilities["audio_model_cached"],
        "local_audio_model": "Spectra-AASIST3 experimental",
        "local_video_ffmpeg": local_capabilities["ffmpeg"],
        "local_media_ready": local_capabilities["image_runtime"] and local_capabilities["audio_runtime"] and local_capabilities["ffmpeg"] and local_capabilities["image_model_cached"] and local_capabilities["audio_model_cached"],
        "audio_transcription_configured": bool(settings.openai_api_key.strip()),
        "database_configured": bool(settings.database_url),
        "database_status": database_status,
        "encrypted_storage_configured": bool(settings.data_encryption_key),
        "openai_configured": bool(settings.openai_api_key.strip()),
        "news_insight_provider": "OpenAI" if settings.openai_api_key.strip() else "Gemini" if settings.gemini_api_key.strip() else "local fallback",
    }


@app.post("/api/feedback", status_code=201)
async def submit_user_feedback(payload: UserFeedbackCreate, db: Session = Depends(get_db)):
    """Store only explicit, non-identifying, encrypted product feedback."""
    require_encryption_key()
    feedback = UserFeedback(area=payload.area, rating=payload.rating, message=payload.message.strip())
    try:
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
    except Exception as exc:
        db.rollback()
        logger.warning("user_feedback_store_failed type=%s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="feedback_storage_unavailable") from exc
    return {"id": feedback.id, "status": "received"}


@app.get("/api/admin/feedback", dependencies=[Depends(require_client_scope("feedback:read"))])
async def read_user_feedback(limit: int = 100, db: Session = Depends(get_db)):
    rows = db.scalars(select(UserFeedback).order_by(UserFeedback.created_at.desc()).limit(max(1, min(limit, 500)))).all()
    return [{"id": row.id, "area": row.area, "rating": row.rating, "message": row.message, "created_at": row.created_at} for row in rows]


@app.get("/api/admin/bugs", dependencies=[Depends(require_client_scope("bugs:read"))])
async def read_bug_reports(limit: int = 100):
    return recent_bugs(limit)


@app.get("/api/news/config")
async def news_config():
    return {
        "cache_ttl_seconds": max(0, settings.news_cache_ttl),
        "auto_refresh_interval_seconds": 600,
        "request_timeout_seconds": max(2, settings.news_request_timeout),
        "openai_configured": bool(settings.openai_api_key.strip()),
        "gemini_configured": bool(settings.gemini_api_key.strip()),
    }


@app.get("/api/news/sources/status")
async def news_sources_health():
    return news_sources_status()


@app.post("/api/news/diagnostics")
async def news_diagnostics():
    """Run bounded DNS/TCP/TLS/HTTP checks against allowlisted news providers."""
    global _NEWS_DIAGNOSTIC_CACHE
    now = time.time()
    if _NEWS_DIAGNOSTIC_CACHE and now - _NEWS_DIAGNOSTIC_CACHE[0] < 30:
        return {**copy.deepcopy(_NEWS_DIAGNOSTIC_CACHE[1]), "cache_hit": True}
    async with _NEWS_DIAGNOSTIC_LOCK:
        now = time.time()
        if _NEWS_DIAGNOSTIC_CACHE and now - _NEWS_DIAGNOSTIC_CACHE[0] < 30:
            return {**copy.deepcopy(_NEWS_DIAGNOSTIC_CACHE[1]), "cache_hit": True}
        report = await diagnosticar_fontes()
        _NEWS_DIAGNOSTIC_CACHE = (time.time(), report)
        return report


def _evidence_record(record: Evidence) -> dict:
    return {
        "id": record.id,
        "kind": record.kind,
        "value": record.value,
        "sha256": record.sha256,
        "source_url": record.source_url,
        "source_name": record.source_name,
        "captured_at": record.captured_at,
    }


def _investigation_record(record: Investigation) -> dict:
    return {
        "id": record.id,
        "title": record.title,
        "summary": record.summary,
        "jurisdiction": record.jurisdiction,
        "status": record.status,
        "created_by": record.created_by,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


@app.post("/api/investigations", status_code=201, dependencies=[Depends(require_scope("investigations:write")), Depends(require_encryption_key)])
def create_investigation(payload: InvestigationCreate, client=Depends(require_scope("investigations:write")), db: Session = Depends(get_db)):
    record = Investigation(
        title=payload.title.strip(),
        summary=payload.summary.strip() if payload.summary else None,
        jurisdiction=payload.jurisdiction.strip().upper() if payload.jurisdiction else None,
        created_by=client.name if client else settings.founder_name,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _investigation_record(record)


@app.get("/api/investigations", dependencies=[Depends(require_scope("investigations:read")), Depends(require_encryption_key)])
def list_investigations(limit: int = 50, client=Depends(require_scope("investigations:read")), db: Session = Depends(get_db)):
    safe_limit = min(max(limit, 1), 100)
    query = select(Investigation)
    if client:
        query = query.where(Investigation.created_by == client.name)
    records = db.scalars(query.order_by(Investigation.updated_at.desc()).limit(safe_limit)).all()
    return {"investigations": [_investigation_record(record) for record in records]}


@app.get("/api/investigations/{investigation_id}", dependencies=[Depends(require_scope("investigations:read")), Depends(require_encryption_key)])
def get_investigation(investigation_id: str, client=Depends(require_scope("investigations:read")), db: Session = Depends(get_db)):
    record = db.get(Investigation, investigation_id)
    if not record or (client and record.created_by != client.name):
        raise HTTPException(status_code=404, detail="investigation_not_found")
    response = _investigation_record(record)
    response["evidence"] = [_evidence_record(item) for item in record.evidence]
    return response


@app.post("/api/investigations/{investigation_id}/evidence", status_code=201, dependencies=[Depends(require_scope("investigations:write")), Depends(require_encryption_key)])
def add_evidence(investigation_id: str, payload: EvidenceCreate, client=Depends(require_scope("investigations:write")), db: Session = Depends(get_db)):
    investigation = db.get(Investigation, investigation_id)
    if not investigation or (client and investigation.created_by != client.name):
        raise HTTPException(status_code=404, detail="investigation_not_found")
    value = payload.value.strip()
    import hashlib

    record = Evidence(
        investigation_id=investigation_id,
        kind=payload.kind,
        value=value,
        sha256=hashlib.sha256(value.encode("utf-8")).hexdigest(),
        source_url=payload.source_url.strip() if payload.source_url else None,
        source_name=payload.source_name.strip() if payload.source_name else None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _evidence_record(record)


@app.post("/api/evidence/{evidence_id}/reviews", status_code=201, dependencies=[Depends(require_scope("reviews:write")), Depends(require_encryption_key)])
def review_evidence(
    evidence_id: str,
    payload: ReviewCreate,
    client=Depends(require_scope("reviews:write")),
    db: Session = Depends(get_db),
):
    evidence = db.get(Evidence, evidence_id)
    investigation = db.get(Investigation, evidence.investigation_id) if evidence else None
    if not evidence or not investigation or (client and investigation.created_by != client.name):
        raise HTTPException(status_code=404, detail="evidence_not_found")
    review = Review(
        evidence_id=evidence_id,
        verdict=payload.verdict,
        rationale=payload.rationale.strip(),
        reviewer=payload.reviewer.strip(),
        submitted_by=client.name if client else None,
        verified=False,
        verified_by=None,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return {
        "id": review.id,
        "verdict": review.verdict,
        "verified": review.verified,
        "training_candidate_check": False,
    }


@app.get("/api/models", dependencies=[Depends(require_scope("models:read"))])
def list_models(db: Session = Depends(get_db)):
    records = db.scalars(select(ModelVersion).order_by(ModelVersion.created_at.desc())).all()
    return {
        "models": [
            {
                "id": item.id,
                "name": item.name,
                "version": item.version,
                "metrics": item.metrics_json,
                "training_examples": item.training_examples,
                "status": item.status,
                "approved_by": item.approved_by,
                "created_at": item.created_at,
            }
            for item in records
        ]
    }


@app.post("/api/models/{model_id}/approve", dependencies=[Depends(require_scope("models:approve"))])
def approve_model(model_id: str, payload: ModelApproval, db: Session = Depends(get_db)):
    model = db.get(ModelVersion, model_id)
    if not model:
        raise HTTPException(status_code=404, detail="model_not_found")
    if model.status != "candidate":
        raise HTTPException(status_code=409, detail="model_not_candidate")
    for active in db.scalars(select(ModelVersion).where(ModelVersion.status == "active")):
        active.status = "superseded"
    try:
        metrics = json.loads(model.metrics_json or "{}")
    except (TypeError, ValueError):
        metrics = {}
    if not isinstance(metrics, dict):
        metrics = {}
    metrics["independent_evaluation"] = {
        "dataset_id": payload.evaluation_dataset_id.strip(),
        "examples": payload.evaluation_examples,
        "false_positive_rate": payload.false_positive_rate,
        "false_negative_rate": payload.false_negative_rate,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    model.metrics_json = json.dumps(metrics, ensure_ascii=False, sort_keys=True)
    model.status = "active"
    model.approved_by = payload.approved_by.strip()
    db.commit()
    return {"id": model.id, "version": model.version, "status": model.status}


# Partner endpoints use a mandatory API key in every environment. Investigation
# records are partitioned by integration name; legacy /api routes remain for UI.
def _partner_investigation_or_404(db: Session, investigation_id: str, client_name: str) -> Investigation:
    record = db.get(Investigation, investigation_id)
    if not record or record.created_by != client_name:
        raise HTTPException(status_code=404, detail="investigation_not_found")
    return record


@app.post("/api/v1/investigations", status_code=201, tags=["Partner investigations"])
def partner_create_investigation(
    payload: InvestigationCreate,
    client=Depends(require_client_scope("investigations:write")),
    _encryption=Depends(require_encryption_key),
    db: Session = Depends(get_db),
):
    record = Investigation(
        title=payload.title.strip(),
        summary=payload.summary.strip() if payload.summary else None,
        jurisdiction=payload.jurisdiction.strip().upper() if payload.jurisdiction else None,
        created_by=client.name,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _investigation_record(record)


@app.get("/api/v1/investigations", tags=["Partner investigations"])
def partner_list_investigations(
    limit: int = 50,
    client=Depends(require_client_scope("investigations:read")),
    _encryption=Depends(require_encryption_key),
    db: Session = Depends(get_db),
):
    records = db.scalars(select(Investigation).where(Investigation.created_by == client.name).order_by(Investigation.updated_at.desc()).limit(min(max(limit, 1), 100))).all()
    return {"investigations": [_investigation_record(item) for item in records]}


@app.get("/api/v1/investigations/{investigation_id}", tags=["Partner investigations"])
def partner_get_investigation(
    investigation_id: str,
    client=Depends(require_client_scope("investigations:read")),
    _encryption=Depends(require_encryption_key),
    db: Session = Depends(get_db),
):
    record = _partner_investigation_or_404(db, investigation_id, client.name)
    response = _investigation_record(record)
    response["evidence"] = [_evidence_record(item) for item in record.evidence]
    return response


@app.post("/api/v1/investigations/{investigation_id}/evidence", status_code=201, tags=["Partner investigations"])
def partner_add_evidence(
    investigation_id: str,
    payload: EvidenceCreate,
    client=Depends(require_client_scope("investigations:write")),
    _encryption=Depends(require_encryption_key),
    db: Session = Depends(get_db),
):
    _partner_investigation_or_404(db, investigation_id, client.name)
    import hashlib
    value = payload.value.strip()
    record = Evidence(investigation_id=investigation_id, kind=payload.kind, value=value,
                      sha256=hashlib.sha256(value.encode("utf-8")).hexdigest(),
                      source_url=payload.source_url.strip() if payload.source_url else None,
                      source_name=payload.source_name.strip() if payload.source_name else None)
    db.add(record)
    db.commit()
    db.refresh(record)
    return _evidence_record(record)


@app.post("/api/v1/evidence/{evidence_id}/reviews", status_code=201, tags=["Partner investigations"])
def partner_review_evidence(
    evidence_id: str,
    payload: ReviewCreate,
    client=Depends(require_client_scope("reviews:write")),
    _encryption=Depends(require_encryption_key),
    db: Session = Depends(get_db),
):
    evidence = db.get(Evidence, evidence_id)
    if not evidence or not db.get(Investigation, evidence.investigation_id) or db.get(Investigation, evidence.investigation_id).created_by != client.name:
        raise HTTPException(status_code=404, detail="evidence_not_found")
    review = Review(evidence_id=evidence_id, verdict=payload.verdict, rationale=payload.rationale.strip(),
                    reviewer=payload.reviewer.strip(), submitted_by=client.name,
                    verified=False, verified_by=None)
    db.add(review)
    db.commit()
    db.refresh(review)
    return {"id": review.id, "verdict": review.verdict, "verified": review.verified,
            "training_candidate_check": False}


@app.post("/api/v1/reviews/{review_id}/verify", status_code=200, tags=["Partner investigations"])
def partner_verify_review(
    review_id: str,
    background_tasks: BackgroundTasks,
    client=Depends(require_client_scope("reviews:verify")),
    _encryption=Depends(require_encryption_key),
    db: Session = Depends(get_db),
):
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="review_not_found")
    if review.submitted_by and review.submitted_by == client.name:
        raise HTTPException(status_code=403, detail="independent_reviewer_required")
    if review.verified:
        raise HTTPException(status_code=409, detail="review_already_verified")
    review.verified = True
    review.verified_by = client.name
    db.commit()
    background_tasks.add_task(maybe_train_candidate)
    return {"id": review.id, "verified": True, "verified_by": review.verified_by, "training_candidate_check": True}


@app.get("/api/v1/models", tags=["Partner models"])
def partner_list_models(client=Depends(require_client_scope("models:read")), db: Session = Depends(get_db)):
    return list_models(db)


@app.post("/api/v1/models/{model_id}/approve", tags=["Partner models"])
def partner_approve_model(model_id: str, payload: ModelApproval,
                          client=Depends(require_client_scope("models:approve")), db: Session = Depends(get_db)):
    return approve_model(model_id, payload, db)


async def _record_news_provider_errors(request: Request, result: dict):
    status_by_code = {
        "limite_de_pedidos": 429,
        "timeout": 504,
        "chave_invalida": 503,
        "indisponivel": 502,
        "pedido_rejeitado": 502,
        "servico_indisponivel": 502,
        "resposta_invalida": 502,
        "endpoint_nao_encontrado": 502,
        "acesso_negado": 502,
        "feed_nao_disponivel": 502,
        "rss_invalido": 502,
        "erro_interno": 502,
    }
    request_id = _request_id(request)
    for provider, outcome in result["provedores"].items():
        if outcome["estado"] != "erro":
            continue
        code = outcome.get("codigo") or "desconhecido"
        await record_bug(
            method=request.method,
            path=request.url.path,
            status=status_by_code.get(code, 502),
            detail={"provider": provider, "error": code},
            request_id=request_id,
        )


@app.get("/api/news/tools")
async def news_tools():
    return NEWS_TOOLS_SCHEMA


@app.post("/api/news/search")
async def news_search(payload: NewsSearchRequest, request: Request):
    result = await pesquisar_noticias_na_hora(
        payload.tema,
        payload.pais,
        payload.limite,
        settings.newsdata_api_key,
        settings.gnews_api_key,
        settings.newsapi_api_key,
        payload.force_refresh,
        settings,
        payload.idioma,
    )
    await _record_news_provider_errors(request, result)
    return result


@app.post("/api/news/insights")
async def news_insights(payload: NewsInsightRequest, request: Request):
    articles = [article.model_dump() for article in payload.artigos]
    cache_material = payload.idioma + "|" + payload.tema.casefold() + "|" + "|".join(
        f"{article['titulo']}:{article['fonte']}:{article.get('data_publicacao') or ''}" for article in articles
    )
    cache_key = str(uuid.uuid5(uuid.NAMESPACE_URL, cache_material))
    cached_insight = _NEWS_INSIGHT_CACHE.get(cache_key)
    if cached_insight and time.time() - cached_insight[0] <= max(0, settings.news_cache_ttl):
        cached_response = copy.deepcopy(cached_insight[1])
        cached_response["cache_hit"] = True
        return cached_response
    try:
        if settings.openai_api_key.strip():
            insight = await analyze_news_headlines_with_openai(
                payload.tema, articles, settings.openai_api_key, settings.openai_model, payload.idioma,
            )
            provider = "OpenAI"
        else:
            insight = await analyze_news_headlines_with_gemini(
                payload.tema, articles, settings.gemini_api_key, settings.gemini_model, payload.idioma,
            )
            provider = "Gemini"
        note = "Resposta gerada apenas com os titulos e fontes recebidos. Nao confirma os factos nem substitui a leitura das publicacoes."
    except GeminiServiceError as exc:
        provider_name = "openai" if settings.openai_api_key.strip() else "gemini"
        await record_bug(method=request.method, path=request.url.path, status=exc.status_code,
                         detail={"provider": provider_name, "error": exc.detail}, request_id=_request_id(request))
        insight = summarize_headlines_without_model(payload.tema, articles, payload.idioma)
        provider = "EKTHETO - resumo local de contingencia"
        note = f"O fornecedor {provider_name} não gerou uma resposta ({exc.detail}). Esta síntese local usa apenas os títulos recebidos e não é uma resposta de IA."
    response_payload = {
        "tema": payload.tema,
        "insight": insight,
        "contingencia": provider not in {"OpenAI", "Gemini"},
        "base": [{"titulo": item.titulo, "fonte": item.fonte, "data_publicacao": item.data_publicacao} for item in payload.artigos],
        "nota": note,
        "provider": provider,
    }
    if not response_payload["contingencia"]:
        _NEWS_INSIGHT_CACHE[cache_key] = (time.time(), copy.deepcopy(response_payload))
        if len(_NEWS_INSIGHT_CACHE) > 200:
            oldest_key = min(_NEWS_INSIGHT_CACHE, key=lambda key: _NEWS_INSIGHT_CACHE[key][0])
            _NEWS_INSIGHT_CACHE.pop(oldest_key, None)
    return response_payload


@app.post("/api/investigation/sources")
async def investigation_sources(
    payload: ImageInvestigationSourcesRequest,
    request: Request,
):
    image_search, news_search = await asyncio.gather(
        search_commons_images(payload.query, payload.limite),
        pesquisar_noticias_na_hora(
            payload.query,
            payload.pais,
            payload.limite,
            settings.newsdata_api_key,
            settings.gnews_api_key,
            settings.newsapi_api_key,
            config=settings,
            idioma=payload.idioma,
        ),
        return_exceptions=True,
    )
    if isinstance(image_search, BaseException):
        if not isinstance(image_search, ImageSourceError):
            raise image_search
        image_results = {
            "estado": "erro",
            "fonte": "Wikimedia Commons",
            "codigo": image_search.detail,
            "resultados": [],
        }
        await record_bug(
            method=request.method,
            path=request.url.path,
            status=image_search.status_code,
            detail={"provider": "wikimedia_commons", "error": image_search.detail},
            request_id=_request_id(request),
        )
    else:
        image_results = image_search
    if isinstance(news_search, BaseException):
        raise news_search
    await _record_news_provider_errors(request, news_search)
    return {
        "consulta": payload.query,
        "imagens": image_results,
        "noticias": news_search,
        "nota": "A pesquisa envia apenas o texto da consulta; a imagem não é enviada.",
    }


@app.post("/api/news/tools/execute")
async def news_tool(payload: NewsToolInvocation, request: Request):
    try:
        result = await execute_news_tool(
            payload.name,
            payload.arguments,
            settings.newsdata_api_key,
            settings.gnews_api_key,
            settings.newsapi_api_key,
        config=settings,
        )
    except NewsServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    await _record_news_provider_errors(request, result)
    return result


@app.post("/api/analyze")
async def analyze(
    request: Request,
    file: UploadFile = File(...),
    use_gemini: bool = Form(default=False),
    language: str = Form(default="pt"),
):
    image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="image_too_large")
    try:
        validate_image(image_bytes)
        mode = settings.local_media_mode.strip().lower()
        if mode not in {"local", "auto", "sightengine"}:
            raise HTTPException(status_code=500, detail="local_media_mode_invalid")
        local_mode = mode in {"local", "auto"}
        if local_mode:
            if not _local_runtime_available("onnxruntime"):
                raise MediaDeepfakeError(503, "local_image_runtime_missing")
            local_result = await asyncio.to_thread(analyze_image_local, image_bytes)
            if local_result.get("provider") != "EKTHETO local (Detectra v1 experimental)":
                raise MediaDeepfakeError(503, "local_image_model_unavailable")
            score = local_result["score"]
            generator_scores = ()
            deepfake_score = None
            analysis_provider = local_result["provider"]
            analysis_model = local_result["model"]
            analysis_disclaimer = local_result["disclaimer"]
        elif mode == "sightengine":
            if not settings.sightengine_user or not settings.sightengine_secret:
                raise HTTPException(status_code=503, detail="analysis_not_configured")
            result = await asyncio.to_thread(analyze_image, image_bytes, settings.sightengine_user, settings.sightengine_secret)
            score = result.score
            generator_scores = result.generator_scores
            deepfake_score = result.deepfake_score
            analysis_provider = "Sightengine"
            analysis_model = "Sightengine media detector"
            analysis_disclaimer = "Pontuações do modelo são estimativas e não provam autenticidade."
        else:
            raise HTTPException(status_code=500, detail="local_media_mode_invalid")
    except ValueError as exc:
        code = str(exc) or "invalid"
        status = 413 if code in {"size", "dimensions"} else 422
        raise HTTPException(status_code=status, detail=code) from exc
    except AnalysisError as exc:
        status = {
            "credentials": 503,
            "rate_limit": 429,
            "unavailable": 503,
            "timeout": 504,
            "network": 502,
        }.get(str(exc), 502)
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except MediaDeepfakeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    gemini_result = None
    if use_gemini:
        try:
            assessment = await analyze_image_with_gemini(
                image_bytes,
                settings.gemini_api_key,
                settings.gemini_model,
                language if language in {"pt", "en", "es"} else "pt",
            )
            gemini_result = {"estado": "ok", "avaliacao": assessment}
        except GeminiServiceError as exc:
            gemini_result = {"estado": "erro", "codigo": exc.detail}
            await record_bug(
                method=request.method,
                path=request.url.path,
                status=exc.status_code,
                detail={"provider": "gemini", "error": exc.detail},
                request_id=_request_id(request),
            )

    return {
        "score": score,
        "verdict": ("high" if score >= 0.65 else "low" if score <= 0.35 else "inconclusive") if analysis_provider.startswith("EKTHETO local") else classify_score(score),
        "generator_scores": [
            {"name": name, "score": score}
            for name, score in generator_scores
        ],
        "deepfake_score": deepfake_score,
        "provider": analysis_provider,
        "model": analysis_model,
        "metadata": extract_image_metadata(image_bytes),
        "provenance": inspect_image_provenance(image_bytes),
        "gemini": gemini_result,
        "disclaimer": analysis_disclaimer,
    }


@app.post("/api/v1/analyze", tags=["Partner analysis"], dependencies=[Depends(require_client_scope("analysis:write"))])
async def partner_analyze(
    request: Request,
    file: UploadFile = File(...),
    use_gemini: bool = Form(default=False),
    language: str = Form(default="pt"),
):
    return await analyze(request, file, use_gemini, language)


@app.post("/api/metadata/inspect")
async def inspect_metadata(file: UploadFile = File(...)):
    image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="image_too_large")
    try:
        report = inspect_image_provenance(image_bytes)
    except ValueError as exc:
        code = str(exc) or "invalid"
        status = 413 if code in {"size", "dimensions"} else 422
        raise HTTPException(status_code=status, detail=code) from exc
    return report


@app.post("/api/v1/metadata/inspect", tags=["Partner analysis"], dependencies=[Depends(require_client_scope("metadata:read"))])
async def partner_inspect_metadata(file: UploadFile = File(...)):
    return await inspect_metadata(file)


@app.post("/api/analyze-audio")
async def analyze_audio(
    file: UploadFile = File(...),
    consent: bool = Form(default=False),
    include_transcription: bool = Form(default=False),
    language: str = Form(default="pt"),
):
    if not consent:
        raise HTTPException(status_code=400, detail="audio_consent_required")
    audio_bytes = await file.read(MAX_AUDIO_BYTES + 1)
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="audio_too_large")
    if not audio_bytes:
        raise HTTPException(status_code=422, detail="audio_empty")
    validation_path: Path | None = None
    validation_result: dict[str, object]
    try:
        with tempfile.NamedTemporaryFile(prefix="ektheto-media-", suffix=".upload", dir=MEDIA_TEMP_DIR, delete=False) as temp_file:
            validation_path = Path(temp_file.name)
            temp_file.write(audio_bytes)
        validation_result = validate_media_file(validation_path, expected_type="audio")
    except OSError as exc:
        raise HTTPException(status_code=503, detail="media_temp_storage_unavailable") from exc
    finally:
        if validation_path is not None:
            validation_path.unlink(missing_ok=True)
    if not validation_result["valido"]:
        error = str(validation_result.get("erro") or "audio_format")
        status = 503 if error == "verificador_de_codec_indisponivel" else 422 if error in {"ficheiro_vazio", "ficheiro_ilegivel", "ficheiro_corrompido_ou_codec_ilegivel"} else 415
        raise HTTPException(status_code=status, detail=error)
    content_type = str(validation_result["mimeType"])
    detection: dict[str, object]
    transcription: dict[str, object] | None = None
    try:
        mode = settings.local_media_mode.strip().lower()
        if mode == "local" or (mode == "auto" and _local_runtime_available("onnxruntime", "soundfile", "librosa")):
            speech_result = await asyncio.to_thread(analyze_audio_local, audio_bytes, file.filename or MEDIA_EXTENSIONS.get(content_type, ".audio"))
        elif mode == "sightengine":
            if not settings.sightengine_user or not settings.sightengine_secret:
                raise MediaDeepfakeError(503, "sightengine_credentials_or_plan")
            speech_result = await asyncio.to_thread(analyze_speech_deepfake, audio_bytes, settings.sightengine_user, settings.sightengine_secret)
            speech_result["provider"] = "Sightengine"
        elif mode == "auto":
            raise MediaDeepfakeError(503, "local_audio_runtime_missing")
        else:
            missing = "local_audio_runtime_missing" if not _local_runtime_available("onnxruntime", "soundfile", "librosa") else "local_model_not_configured"
            raise MediaDeepfakeError(503, missing)
        if mode in {"local", "auto"} and speech_result.get("provider") != "EKTHETO local (Spectra-AASIST3)":
            raise MediaDeepfakeError(503, "local_audio_model_unavailable")
        detection = {"estado": "ok", **speech_result}
    except MediaDeepfakeError as exc:
        detection = {"estado": "erro", "codigo": exc.detail}
    if include_transcription and settings.openai_api_key.strip():
        try:
            assessment = await analyze_audio_with_openai(
                audio_bytes, content_type, settings.openai_api_key, settings.openai_model,
                language if language in {"pt", "en", "es"} else "pt",
            )
            transcription = {"estado": "ok", "avaliacao": assessment}
        except GeminiServiceError as exc:
            transcription = {"estado": "erro", "codigo": exc.detail}
    elif include_transcription:
        transcription = {"estado": "erro", "codigo": "openai_not_configured"}
    else:
        transcription = {"estado": "nao_solicitada"}
    return {
        "tipo": "audio",
        "detecao": "sinais_de_fala_sintetica" if detection.get("estado") == "ok" else detection.get("codigo", "indisponivel"),
        "confianca": detection.get("ai_speech_score") if detection.get("estado") == "ok" else None,
        "deepfake_detection": detection,
        "media_validation": validation_result,
        "transcription": transcription,
        "provider": detection.get("provider", "unavailable"),
        "disclaimer": "A pontuação de voz sintética é uma estimativa e não prova quem falou. A transcrição e o resumo podem conter erros; não confirmam a autenticidade do áudio.",
    }


@app.post("/api/analyze-video")
async def analyze_video(file: UploadFile = File(...), consent: bool = Form(default=False)):
    if not consent:
        raise HTTPException(status_code=400, detail="media_consent_required")
    video_bytes = await file.read(MAX_VIDEO_BYTES + 1)
    if len(video_bytes) > MAX_VIDEO_BYTES:
        raise HTTPException(status_code=413, detail="video_too_large")
    validation_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix="ektheto-media-", suffix=".upload", dir=MEDIA_TEMP_DIR, delete=False) as temp_file:
            validation_path = Path(temp_file.name)
            temp_file.write(video_bytes)
        validation_result = validate_media_file(validation_path, expected_type="video")
    except OSError as exc:
        raise HTTPException(status_code=503, detail="media_temp_storage_unavailable") from exc
    finally:
        if validation_path is not None:
            validation_path.unlink(missing_ok=True)
    if not validation_result["valido"]:
        error = str(validation_result.get("erro") or "video_format")
        status = 503 if error == "verificador_de_codec_indisponivel" else 422 if error in {"ficheiro_vazio", "ficheiro_ilegivel", "ficheiro_corrompido_ou_codec_ilegivel"} else 415
        raise HTTPException(status_code=status, detail=error)
    filename = MEDIA_EXTENSIONS.get(str(validation_result["mimeType"]), ".mp4")
    try:
        mode = settings.local_media_mode.strip().lower()
        if mode == "local" or (mode == "auto" and _local_runtime_available("onnxruntime")):
            if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
                raise MediaDeepfakeError(503, "local_video_ffmpeg_missing")
            result = await asyncio.to_thread(analyze_video_local, video_bytes, filename)
        elif mode == "sightengine":
            if not settings.sightengine_user or not settings.sightengine_secret:
                raise MediaDeepfakeError(503, "sightengine_credentials_or_plan")
            result = await asyncio.to_thread(analyze_video_deepfake, video_bytes, filename, settings.sightengine_user, settings.sightengine_secret)
            result["provider"] = "Sightengine"
        else:
            missing = "local_image_runtime_missing" if not _local_runtime_available("onnxruntime") else "local_video_ffmpeg_missing"
            raise MediaDeepfakeError(503, missing)
    except MediaDeepfakeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return {
        **result,
        "tipo": "video",
        "detecao": "sinal_visual_de_geracao_ia" if result.get("ai_generated_score") is not None else "indisponivel",
        "confianca": result.get("ai_generated_score"),
        "media_validation": validation_result,
        "provider": result.get("provider", "Sightengine"),
        "disclaimer": "Análise por amostragem de frames. A pontuação máxima é um sinal para investigar, não prova de manipulação ou autenticidade.",
    }


@app.post("/api/analyze-image-url")
async def analyze_image_link(url: str = Form(..., max_length=2_000), consent: bool = Form(default=False)):
    if not consent:
        raise HTTPException(status_code=400, detail="media_consent_required")
    try:
        mode = settings.local_media_mode.strip().lower()
        if mode not in {"local", "auto", "sightengine"}:
            raise HTTPException(status_code=500, detail="local_media_mode_invalid")
        if mode == "sightengine":
            if not settings.sightengine_user or not settings.sightengine_secret:
                raise HTTPException(status_code=503, detail="analysis_not_configured")
            result = await asyncio.to_thread(analyze_image_url, url, settings.sightengine_user, settings.sightengine_secret)
        elif mode in {"local", "auto"} and _local_runtime_available("onnxruntime"):
            safe_url = validate_public_image_url(url)
            image_bytes, image_type = await asyncio.to_thread(fetch_public_image, safe_url, MAX_IMAGE_BYTES)
            if image_type not in {"image/jpeg", "image/png", "image/webp", "image/bmp"}:
                raise MediaDeepfakeError(415, "invalid_image")
            if not image_bytes:
                raise MediaDeepfakeError(422, "invalid_image")
            with Image.open(io.BytesIO(image_bytes)) as linked_image:
                if linked_image.width <= 0 or linked_image.height <= 0 or linked_image.width * linked_image.height > MAX_IMAGE_PIXELS:
                    raise MediaDeepfakeError(422, "invalid_image")
            await asyncio.to_thread(validate_image, image_bytes)
            result = await asyncio.to_thread(analyze_image_local, image_bytes)
            if result.get("provider") != "EKTHETO local (Detectra v1 experimental)":
                raise MediaDeepfakeError(503, "local_image_model_unavailable")
            return {
                "score": result["score"], "deepfake_score": None, "generator_scores": [],
                "provider": result["provider"], "disclaimer": result["disclaimer"],
            }
        if mode in {"local", "auto"}:
            raise MediaDeepfakeError(503, "local_image_runtime_missing")
        if mode == "sightengine":
            raise HTTPException(status_code=503, detail="analysis_not_configured")
    except MediaDeepfakeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except HTTPException:
        raise
    except OSError as exc:
        raise HTTPException(status_code=502, detail="image_url_fetch_failed") from exc
    return {
        **result,
        "provider": result.get("provider", "Sightengine"),
        "disclaimer": "Só foi analisado o ficheiro de imagem público indicado pela ligação. A análise não confirma a origem nem o contexto da imagem.",
    }


@app.post("/api/analyze-site-link")
async def analyze_site_link(url: str = Form(..., max_length=2_000)):
    try:
        return inspect_site_link(url)
    except SiteLinkError as exc:
        raise HTTPException(status_code=422, detail=exc.detail) from exc


@app.post("/api/v1/analyze-audio", tags=["Partner analysis"], dependencies=[Depends(require_client_scope("audio:write"))])
async def partner_analyze_audio(
    file: UploadFile = File(...),
    consent: bool = Form(default=False),
    include_transcription: bool = Form(default=False),
    language: str = Form(default="pt"),
):
    return await analyze_audio(file, consent, include_transcription, language)


@app.post("/api/v1/analyze-video", tags=["Partner analysis"], dependencies=[Depends(require_client_scope("analysis:write"))])
async def partner_analyze_video(file: UploadFile = File(...), consent: bool = Form(default=False)):
    return await analyze_video(file, consent)


@app.post("/api/v1/analyze-image-url", tags=["Partner analysis"], dependencies=[Depends(require_client_scope("analysis:write"))])
async def partner_analyze_image_link(url: str = Form(..., max_length=2_000), consent: bool = Form(default=False)):
    return await analyze_image_link(url, consent)


@app.post("/api/v1/news/search", tags=["Partner research"], dependencies=[Depends(require_client_scope("news:read"))])
async def partner_news_search(payload: NewsSearchRequest, request: Request):
    return await news_search(payload, request)


@app.get("/api/v1/news/tools", tags=["Partner research"], dependencies=[Depends(require_client_scope("news:read"))])
async def partner_news_tools():
    return await news_tools()


@app.post("/api/v1/news/insights", tags=["Partner research"], dependencies=[Depends(require_client_scope("news:read"))])
async def partner_news_insights(payload: NewsInsightRequest, request: Request):
    return await news_insights(payload, request)


@app.post("/api/v1/investigation/sources", tags=["Partner research"], dependencies=[Depends(require_client_scope("sources:read"))])
async def partner_investigation_sources(payload: ImageInvestigationSourcesRequest, request: Request):
    return await investigation_sources(payload, request)


@app.get("/", include_in_schema=False)
def frontend() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/", StaticFiles(directory=FRONTEND_DIR), name="frontend-assets")
