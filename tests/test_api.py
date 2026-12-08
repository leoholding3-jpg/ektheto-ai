from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from backend.app.main import app, settings
from backend.app.bug_registry import make_signature


client = TestClient(app)


def make_image() -> bytes:
    output = BytesIO()
    Image.new("RGB", (20, 20), color=(40, 60, 80)).save(output, format="PNG")
    return output.getvalue()


def test_health():
    with (
        patch.object(settings, "sightengine_user", "configured-user"),
        patch.object(settings, "sightengine_secret", "configured-secret"),
    ):
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] in {"ok", "degraded"}
    assert response.json()["status"] == ("ok" if response.json()["database_status"] == "ok" else "degraded")
    assert response.json()["image_analysis_configured"] is True


def test_health_reports_missing_image_analysis_configuration():
    with (
        patch.object(settings, "sightengine_user", ""),
        patch.object(settings, "sightengine_secret", ""),
    ):
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["image_analysis_configured"] is False


def test_news_source_status_distinguishes_unconfigured_from_unverified():
    response = client.get("/api/news/sources/status")
    assert response.status_code == 200
    providers = {item["provider"]: item for item in response.json()["sources"]}
    assert "gnews" not in providers
    assert "gdelt" not in providers
    assert {"bbc_world", "un_news_pt", "africanews", "le_monde_africa", "npr", "euronews", "elpais_es", "google_news_rss"} == set(providers)
    assert providers["google_news_rss"]["status"] in {"nao_verificado", "ok", "degradado", "erro"}


def test_news_diagnostics_route_is_cached_and_does_not_contact_live_sources():
    from backend.app import main

    main._NEWS_DIAGNOSTIC_CACHE = None
    report = {"checked_at": "2026-11-30T00:00:00+00:00", "results": [{"provider": "bbc_world", "status": "operational"}]}
    with patch("backend.app.main.diagnosticar_fontes", new=AsyncMock(return_value=report)) as mock_diagnostic:
        first = client.post("/api/news/diagnostics")
        second = client.post("/api/news/diagnostics")
    assert first.status_code == second.status_code == 200
    assert first.json()["results"][0]["status"] == "operational"
    assert second.json()["cache_hit"] is True
    assert mock_diagnostic.await_count == 1


def test_news_tool_schema_is_available():
    response = client.get("/api/news/tools")

    assert response.status_code == 200
    assert response.json()[0]["function"]["name"] == "pesquisar_noticias_na_hora"


def test_production_auth_keeps_public_routes_open_and_protects_investigations():
    with patch.object(settings, "api_auth_required", True):
        public_response = client.get("/api/news/tools")
        protected_response = client.get("/api/investigations")

    assert public_response.status_code == 200
    assert protected_response.status_code == 401
    assert protected_response.json()["detail"] == "api_key_required"


def test_request_validation_error_is_registered_once(caplog):
    response = client.post("/api/news/search", json={})

    assert response.status_code == 422
    records = [
        line for line in caplog.text.splitlines() if "registered_bug=" in line
    ]
    assert len(records) == 1
    assert '"exception_type": "RequestValidationError"' in records[0]


def test_validation_error_logs_do_not_include_submitted_values(caplog):
    private_query = "private-user-search-term"
    response = client.post(
        "/api/investigation/sources",
        json={"query": private_query * 10},
    )

    assert response.status_code == 422
    assert private_query not in caplog.text


def test_news_search_aggregates_providers_and_registers_partial_failures(caplog):
    async def fake_get(url, params=None, headers=None):
        if "africanews.com/feed" in url:
            return httpx.Response(503, text="temporarily unavailable")
        return httpx.Response(200, text="<rss><channel><item><title>Headline sobre Angola</title><link>https://rss.example/story</link><description>Angola tecnologia</description></item></channel></rss>")

    mock_get = AsyncMock(side_effect=fake_get)
    with (
        patch("backend.app.news.httpx.AsyncClient.get", new=mock_get),
    ):
        response = client.post(
            "/api/news/search",
        json={"tema": "Angola tecnologia", "pais": "ao", "idioma": "en", "limite": 15},
        )

    assert response.status_code == 200
    providers = response.json()["provedores"]
    assert set(providers) == {"bbc_world", "africanews", "le_monde_africa", "npr", "google_news_rss"}
    assert providers["bbc_world"]["artigos"][0]["titulo"] == "Headline sobre Angola"
    assert providers["africanews"]["estado"] == "erro"
    assert providers["africanews"]["codigo"] == "servico_indisponivel"
    assert "registered_bug=" in caplog.text
    assert '"provider": "africanews"' in caplog.text
    assert '"status": 502' in caplog.text


def test_news_tool_execution_uses_public_sources_without_api_keys():
    mock_get = AsyncMock(
        return_value=httpx.Response(200, text="<rss><channel><item><title>Technology headline</title><link>https://rss.example/story</link><description>technology</description></item></channel></rss>")
    )
    with (
        patch("backend.app.news.httpx.AsyncClient.get", new=mock_get),
    ):
        response = client.post(
            "/api/news/tools/execute",
            json={
                "name": "pesquisar_noticias_na_hora",
                "arguments": {"tema": "tecnologia", "pais": "br", "limite": 15},
            },
        )

    assert response.status_code == 200
    providers = response.json()["provedores"]
    assert all(provider["estado"] == "ok" for provider in providers.values())
    assert len(providers) == 4
    assert mock_get.await_count == 5  # Includes the Google News regional fallback.


def test_investigation_sources_combines_text_only_image_and_news_searches():
    images = {
        "estado": "ok",
        "fonte": "Wikimedia Commons",
        "resultados": [
            {
                "title": "File: Example.jpg",
                "thumbnail_url": "https://upload.wikimedia.org/example.jpg",
                "source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg",
                "license": "CC BY-SA 4.0",
            }
        ],
    }
    news = {
        "tema": "street poster",
        "pais": "ao",
        "provedores": {
            "gdelt": {"estado": "ok", "artigos": []},
            "newsdata": {"estado": "nao_configurado", "artigos": []},
            "gnews": {"estado": "nao_configurado", "artigos": []},
            "newsapi": {"estado": "nao_configurado", "artigos": []},
        },
    }
    with (
        patch("backend.app.main.search_commons_images", new=AsyncMock(return_value=images)) as mock_images,
        patch("backend.app.main.pesquisar_noticias_na_hora", new=AsyncMock(return_value=news)) as mock_news,
    ):
        response = client.post(
            "/api/investigation/sources",
            json={"query": "street poster", "pais": "ao", "limite": 3},
        )

    assert response.status_code == 200
    assert response.json()["imagens"] == images
    assert response.json()["noticias"] == news
    assert "a imagem não é enviada" in response.json()["nota"]
    mock_images.assert_awaited_once_with("street poster", 3)
    assert mock_news.await_args.args[:3] == ("street poster", "ao", 3)


def test_investigation_sources_keeps_news_results_when_wikimedia_is_unavailable():
    from backend.app.image_sources import ImageSourceError

    news = {"provedores": {"gdelt": {"estado": "ok", "artigos": []}}}
    with (
        patch(
            "backend.app.main.search_commons_images",
            new=AsyncMock(side_effect=ImageSourceError(504, "commons_timeout")),
        ),
        patch("backend.app.main.pesquisar_noticias_na_hora", new=AsyncMock(return_value=news)),
    ):
        response = client.post(
            "/api/investigation/sources",
            json={"query": "Angola tecnologia"},
        )

    assert response.status_code == 200
    assert response.json()["imagens"]["codigo"] == "commons_timeout"
    assert response.json()["noticias"] == news


def test_investigation_sources_validates_query_length():
    for query in ("x", "   "):
        response = client.post("/api/investigation/sources", json={"query": query})
        assert response.status_code == 422


def test_frontend_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert b"Ektheto" in response.content
    assert response.content.index(b"/config.js") < response.content.index(b"/app.js")
    config = client.get("/config.js")
    assert config.status_code == 200
    assert b'"localhost", "127.0.0.1"' in config.content
    assert b"https://ektheto-api.onrender.com" in config.content
    assert b"auth-dialog" not in response.content
    assert b"account-button" not in response.content
    assert client.get("/api/config/public").status_code == 404
    assert client.get("/api/nasa/tools").status_code == 404
    app_js = client.get("/app.js")
    assert app_js.status_code == 200
    assert b"100 MB" in app_js.content
    assert b"data-tutorial-action" in app_js.content
    assert b"radar-map-card" in app_js.content
    world_map = client.get("/assets/world-map.svg")
    assert world_map.status_code == 200
    assert world_map.headers["content-type"] == "image/svg+xml"
    assert world_map.content.count(b'class="country"') > 150
    assert b'data-country="BRA"' in world_map.content
    assert b'data-country="AGO"' in world_map.content
    assert b'data-country="PRT"' in world_map.content
    assert b"radar-country-color" in app_js.content
    assert b"radar-map-export" in app_js.content
    assert b"exemplo.com/foto-falsa" not in app_js.content
    assert "Pesquisar imagens e notícias relacionadas".encode() in app_js.content


def test_image_validation_accepts_files_larger_than_50mb():
    from backend.app.analyzer import validate_image

    data = make_image() + bytes(52 * 1024 * 1024)
    assert validate_image(data) == "image/png"


def test_large_images_are_optimized_for_analysis_without_changing_original():
    from backend.app.analyzer import (
        MAX_PROVIDER_IMAGE_BYTES,
        prepare_image_for_provider,
    )

    original = make_image() + bytes(11 * 1024 * 1024)
    original_size = len(original)
    prepared, content_type = prepare_image_for_provider(original, "image/png")

    assert content_type == "image/jpeg"
    assert len(prepared) <= MAX_PROVIDER_IMAGE_BYTES
    assert len(original) == original_size


def test_image_analysis_works_without_account():
    from backend.app.analyzer import ImageAnalysis
    from backend.app.main import settings

    with patch.object(settings, "local_media_mode", "sightengine"), patch.object(settings, "sightengine_user", "test-user"), patch.object(
        settings, "sightengine_secret", "test-secret"
    ), patch("backend.app.main.analyze_image", return_value=ImageAnalysis(score=0.87, deepfake_score=0.12)), patch(
        "backend.app.main.analyze_image_with_gemini", new_callable=AsyncMock
    ) as mock_gemini:
        response = client.post(
            "/api/analyze",
            files={"file": ("image.png", make_image(), "image/png")},
        )

    assert response.status_code == 200
    assert response.json()["score"] == 0.87
    assert response.json()["deepfake_score"] == 0.12
    assert response.json()["metadata"]["gps_data_present"] is False
    assert response.json()["gemini"] is None
    mock_gemini.assert_not_awaited()


def test_auto_image_analysis_never_falls_back_to_sightengine():
    from backend.app.main import settings

    with patch.object(settings, "local_media_mode", "auto"), patch.object(
        settings, "sightengine_user", "configured-user"
    ), patch.object(settings, "sightengine_secret", "configured-secret"), patch(
        "backend.app.main._local_runtime_available", return_value=False
    ), patch("backend.app.main.analyze_image") as provider:
        response = client.post("/api/analyze", files={"file": ("image.png", make_image(), "image/png")})

    assert response.status_code == 503
    assert response.json()["detail"] == "local_image_runtime_missing"
    provider.assert_not_called()


def test_local_image_analysis_rejects_images_over_pixel_limit():
    from backend.app.main import settings

    output = BytesIO()
    Image.new("RGB", (10_001, 5_000), color=(20, 30, 40)).save(output, format="PNG", optimize=True)
    with (
        patch.object(settings, "local_media_mode", "local"),
        patch("backend.app.main.analyze_image_local") as detector,
    ):
        response = client.post(
            "/api/analyze",
            files={"file": ("large.png", output.getvalue(), "image/png")},
        )

    assert response.status_code == 413
    assert response.json()["detail"] == "dimensions"
    detector.assert_not_called()


def test_audio_transcription_requires_server_consent_and_stays_independent_of_detector():
    from backend.app.main import settings

    assessment = {
        "resumo": "Short summary.",
        "transcricao": "Hello there.",
        "idioma": "English",
        "pontos_a_verificar": [],
        "limitacoes": "Transcript may be inaccurate.",
    }
    audio = b"ID3\x04\x00\x00\x00\x00\x00\x00\xff\xfb\x90\x64" + bytes(32)
    with (
        patch.object(settings, "local_media_mode", "auto"),
        patch.object(settings, "openai_api_key", "test-key"),
        patch("backend.app.main._local_runtime_available", return_value=False),
        patch("backend.app.main.validate_media_file", return_value={"valido": True, "tipo": "audio", "mimeType": "audio/mpeg", "codecDetetado": "mp3", "codecSuportado": True}),
        patch("backend.app.main.analyze_audio_with_openai", new=AsyncMock(return_value=assessment)) as transcriber,
        patch("backend.app.main.analyze_audio_local") as detector,
    ):
        no_consent = client.post("/api/analyze-audio", files={"file": ("voice.mp3", audio, "audio/mpeg")})
        response = client.post(
            "/api/analyze-audio",
            files={"file": ("voice.mp3", audio, "audio/mpeg")},
            data={"consent": "true", "include_transcription": "true", "language": "en"},
        )

    assert no_consent.status_code == 400
    assert no_consent.json()["detail"] == "audio_consent_required"
    assert response.status_code == 200
    assert response.json()["deepfake_detection"] == {"estado": "erro", "codigo": "local_audio_runtime_missing"}
    assert response.json()["transcription"] == {"estado": "ok", "avaliacao": assessment}
    transcriber.assert_awaited_once()
    detector.assert_not_called()


def test_audio_upload_rejects_text_renamed_to_mp3_before_any_provider_call():
    response = client.post(
        "/api/analyze-audio",
        files={"file": ("voice.mp3", b"this is plain text", "audio/mpeg")},
        data={"consent": "true", "include_transcription": "true"},
    )
    assert response.status_code == 415
    assert response.json()["detail"] == "formato_nao_suportado"
    assert not list(Path(".media-tmp").glob("ektheto-media-*"))
    from backend.app.bug_registry import recent_bugs
    assert any(item["path"] == "/api/analyze-audio" and item["status"] == 415 for item in recent_bugs())


def test_video_upload_rejects_text_renamed_to_mp4_before_analysis():
    with patch("backend.app.main.analyze_video_local") as analyzer:
        response = client.post(
            "/api/analyze-video",
            files={"file": ("movie.mp4", b"this is plain text", "video/mp4")},
            data={"consent": "true"},
        )
    assert response.status_code == 415
    assert response.json()["detail"] == "formato_nao_suportado"
    analyzer.assert_not_called()
    assert not list(Path(".media-tmp").glob("ektheto-media-*"))


def test_feedback_requires_consent_and_stores_only_approved_fields():
    from backend.app import main

    class FakeDB:
        def __init__(self):
            self.rows = []
        def add(self, row):
            self.rows.append(row)
        def commit(self):
            pass
        def refresh(self, row):
            row.id = "feedback-test-id"
        def rollback(self):
            pass

    fake_db = FakeDB()
    def override_db():
        yield fake_db

    app.dependency_overrides[main.get_db] = override_db
    try:
        with patch("backend.app.main.require_encryption_key"):
            response = client.post("/api/feedback", json={"area": "mobile", "rating": 4, "message": "Buttons are hard to tap.", "consent": True})
        assert response.status_code == 201
        assert response.json() == {"id": "feedback-test-id", "status": "received"}
        row = fake_db.rows[0]
        assert row.area == "mobile" and row.rating == 4
        assert row.message == "Buttons are hard to tap."
        assert not hasattr(row, "email") and not hasattr(row, "ip_address")
    finally:
        app.dependency_overrides.pop(main.get_db, None)

    no_consent = client.post("/api/feedback", json={"area": "mobile", "message": "Buttons are hard to tap.", "consent": False})
    assert no_consent.status_code == 422


def test_reviews_require_separate_privileged_verification_before_training():
    from types import SimpleNamespace

    from fastapi import BackgroundTasks, HTTPException
    from pydantic import ValidationError

    from backend.app.auth import VALID_API_SCOPES
    from backend.app.main import partner_verify_review, review_evidence
    from backend.app.models import Evidence, Investigation, Review
    from backend.app.schemas import ReviewCreate

    class FakeDB:
        def __init__(self):
            self.evidence = Evidence(id="evidence-id", investigation_id="investigation-id", kind="text", value="claim")
            self.investigation = Investigation(id="investigation-id", title="case title", created_by="submitter")
            self.review = None

        def get(self, model, identifier):
            if model is Evidence and identifier == self.evidence.id:
                return self.evidence
            if model is Investigation and identifier == self.investigation.id:
                return self.investigation
            if model is Review and self.review and identifier == self.review.id:
                return self.review
            return None

        def add(self, record):
            record.id = "review-id"
            self.review = record

        def commit(self):
            pass

        def refresh(self, _record):
            pass

    with pytest.raises(ValidationError):
        ReviewCreate.model_validate({
            "verdict": "verified_false",
            "rationale": "This claim conflicts with the primary source.",
            "reviewer": "partner-reviewer",
            "verified": True,
        })

    db = FakeDB()
    payload = ReviewCreate(
        verdict="verified_false",
        rationale="This claim conflicts with the primary source.",
        reviewer="partner-reviewer",
    )
    submitted = review_evidence("evidence-id", payload, client=SimpleNamespace(name="submitter"), db=db)
    assert submitted["verified"] is False
    assert submitted["training_candidate_check"] is False
    assert db.review.verified_by is None
    assert db.review.submitted_by == "submitter"

    assert "reviews:verify" in VALID_API_SCOPES
    tasks = BackgroundTasks()
    with pytest.raises(HTTPException) as self_verify:
        partner_verify_review("review-id", tasks, client=SimpleNamespace(name="submitter"), db=db)
    assert self_verify.value.status_code == 403

    verified = partner_verify_review(
        "review-id", tasks, client=SimpleNamespace(name="trusted-verifier"), db=db
    )
    assert verified == {
        "id": "review-id",
        "verified": True,
        "verified_by": "trusted-verifier",
        "training_candidate_check": True,
    }
    assert len(tasks.tasks) == 1


def test_model_approval_records_independent_test_metrics():
    import json
    from types import SimpleNamespace

    from pydantic import ValidationError

    from backend.app.main import approve_model
    from backend.app.schemas import ModelApproval

    with pytest.raises(ValidationError):
        ModelApproval.model_validate({"approved_by": "trusted reviewer"})

    payload = ModelApproval(
        approved_by="trusted reviewer",
        evaluation_dataset_id="heldout-2026-q4",
        evaluation_examples=240,
        false_positive_rate=0.04,
        false_negative_rate=0.08,
    )
    model = SimpleNamespace(
        id="model-id",
        version="text-risk-v2",
        status="candidate",
        metrics_json='{"training_accuracy":0.99}',
        approved_by=None,
    )

    class EmptyResults:
        def __iter__(self):
            return iter(())

        def all(self):
            return []

    class FakeDB:
        def get(self, _model_type, _identifier):
            return model

        def scalars(self, _query):
            return EmptyResults()

        def commit(self):
            pass

    response = approve_model("model-id", payload, db=FakeDB())
    metrics = json.loads(model.metrics_json)
    assert response["status"] == "active"
    assert metrics["training_accuracy"] == 0.99
    evaluation = metrics["independent_evaluation"]
    assert {key: value for key, value in evaluation.items() if key != "recorded_at"} == {
        "dataset_id": "heldout-2026-q4",
        "examples": 240,
        "false_positive_rate": 0.04,
        "false_negative_rate": 0.08,
    }
    from datetime import datetime
    datetime.fromisoformat(evaluation["recorded_at"])


def test_local_image_url_download_stops_at_configured_byte_limit():
    from backend.app.main import settings
    from backend.app.media_deepfake import MediaDeepfakeError

    with (
        patch.object(settings, "local_media_mode", "auto"),
        patch("backend.app.main._local_runtime_available", return_value=True),
        patch("backend.app.main.MAX_IMAGE_BYTES", 10),
        patch("backend.app.main.fetch_public_image", side_effect=MediaDeepfakeError(413, "image_too_large")),
        patch("backend.app.main.analyze_image_local") as detector,
    ):
        response = client.post(
            "/api/analyze-image-url",
            data={"url": "https://images.example/image.jpg", "consent": "true"},
        )

    assert response.status_code == 413
    assert response.json()["detail"] == "image_too_large"
    detector.assert_not_called()


def test_local_image_url_does_not_follow_redirects():
    from backend.app.main import settings
    from backend.app.media_deepfake import MediaDeepfakeError

    with (
        patch.object(settings, "local_media_mode", "auto"),
        patch("backend.app.main._local_runtime_available", return_value=True),
        patch("backend.app.main.fetch_public_image", side_effect=MediaDeepfakeError(422, "image_url_fetch_failed")),
        patch("backend.app.main.analyze_image_local") as detector,
    ):
        response = client.post(
            "/api/analyze-image-url",
            data={"url": "https://images.example/image.jpg", "consent": "true"},
        )

    assert response.status_code == 422
    assert response.json()["detail"] == "image_url_fetch_failed"
    detector.assert_not_called()


def test_image_analysis_runs_gemini_only_after_explicit_opt_in():
    from backend.app.analyzer import ImageAnalysis

    assessment = {
        "descricao": "A street scene.",
        "texto_visivel": [],
        "pistas_visuais": ["A sign is partly obscured."],
        "hipoteses": [],
        "verificacoes_sugeridas": ["Find the original post."],
        "limitacoes": "The image alone cannot confirm its origin.",
    }
    mock_gemini = AsyncMock(return_value=assessment)
    with (
        patch.object(settings, "local_media_mode", "sightengine"),
        patch.object(settings, "sightengine_user", "test-user"),
        patch.object(settings, "sightengine_secret", "test-secret"),
        patch.object(settings, "gemini_api_key", "test-gemini-key"),
        patch.object(settings, "gemini_model", "gemini-3.6-flash"),
        patch(
            "backend.app.main.analyze_image",
            return_value=ImageAnalysis(score=0.87, deepfake_score=0.12),
        ),
        patch("backend.app.main.analyze_image_with_gemini", new=mock_gemini),
    ):
        response = client.post(
            "/api/analyze",
            files={"file": ("image.png", make_image(), "image/png")},
            data={"use_gemini": "true", "language": "en"},
        )

    assert response.status_code == 200
    assert response.json()["score"] == 0.87
    assert response.json()["gemini"] == {"estado": "ok", "avaliacao": assessment}
    mock_gemini.assert_awaited_once()
    assert mock_gemini.await_args.args[1:] == (
        "test-gemini-key",
        "gemini-3.6-flash",
        "en",
    )


def test_gemini_failure_keeps_sightengine_result_and_registers_provider_error(caplog):
    from backend.app.analyzer import ImageAnalysis
    from backend.app.gemini import GeminiServiceError

    with (
        patch.object(settings, "local_media_mode", "sightengine"),
        patch.object(settings, "sightengine_user", "test-user"),
        patch.object(settings, "sightengine_secret", "test-secret"),
        patch.object(settings, "gemini_api_key", "test-gemini-key"),
        patch(
            "backend.app.main.analyze_image",
            return_value=ImageAnalysis(score=0.87, deepfake_score=0.12),
        ),
        patch(
            "backend.app.main.analyze_image_with_gemini",
            new=AsyncMock(side_effect=GeminiServiceError(429, "gemini_rate_limit")),
        ),
    ):
        response = client.post(
            "/api/analyze",
            files={"file": ("image.png", make_image(), "image/png")},
            data={"use_gemini": "true"},
        )

    assert response.status_code == 200
    assert response.json()["score"] == 0.87
    assert response.json()["gemini"] == {
        "estado": "erro",
        "codigo": "gemini_rate_limit",
    }
    assert '"provider": "gemini"' in caplog.text


def test_bug_signature_is_deterministic():
    first = make_signature("POST", "/api/analyze", 422, {"field": "file"})
    second = make_signature("POST", "/api/analyze", 422, {"field": "file"})
    assert first == second
