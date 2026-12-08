import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from urllib.parse import parse_qs, urlparse
from fastapi.testclient import TestClient

from backend.app import news
from backend.app.gemini import GeminiServiceError
from backend.app.main import app, settings


class StubClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    async def get(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def test_newsdata_v2_article_is_normalized_without_inventing_optional_fields():
    item = news._normalize_article(
        {
            "source": {"name": "Publicação Exemplo"},
            "title": "Título factual",
            "url": "https://example.org/story",
            "published_at": "2026-11-30T10:00:00Z",
            "description": "Descrição recebida da fonte.",
            "media": {"image_url": "https://example.org/image.jpg"},
        },
        "newsdata",
    )

    assert item["title"] == item["titulo"] == "Título factual"
    assert item["sourceName"] == item["fonte"] == "Publicação Exemplo"
    assert item["sourceDomain"] == "example.org"
    assert item["imageUrl"] == "https://example.org/image.jpg"
    assert item["description"] == "Descrição recebida da fonte."
    assert item["publishedAt"] == "2026-11-30T10:00:00+00:00"


def test_google_rss_latest_does_not_filter_out_all_headlines():
    feed = b"""<?xml version='1.0'?><rss><channel>
      <item><title>Angola anuncia investimento</title><link>https://example.org/a</link><description>Economia</description><pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate><source>Fonte A</source></item>
      <item><title>Portugal vence jogo</title><link>https://example.org/b</link><description>Desporto</description></item>
    </channel></rss>"""
    client = StubClient(httpx.Response(200, content=feed, headers={"content-type": "application/rss+xml"}))
    result = asyncio.run(news.buscar_rss(client, "google_news_rss", "https://example.org/rss", "latest", 5))

    assert result["estado"] == "ok"
    assert len(result["artigos"]) == 2
    assert result["artigos"][0]["sourceName"] == "Fonte A"
    assert result["artigos"][0]["description"] == "Economia"


@pytest.mark.parametrize(
    ("idioma", "pais", "expected_hl", "expected_gl", "expected_ceid"),
    [("pt", "ao", "pt-PT", "AO", "AO:pt-PT"), ("pt", "br", "pt-BR", "BR", "BR:pt-BR"), ("pt", "pt", "pt-PT", "PT", "PT:pt-PT"), ("en", "ao", "en-AO", "AO", "AO:en"), ("en", "world", "en-US", "US", "US:en"), ("es", "pt", "es-PT", "PT", "PT:es")],
)
def test_google_news_search_uses_the_selected_language_and_country_edition(idioma, pais, expected_hl, expected_gl, expected_ceid):
    response = httpx.Response(200, text="<rss><channel></channel></rss>")
    client = StubClient(response)
    asyncio.run(news.buscar_google_news_rss(client, "latest", pais, 5, idioma))
    query = parse_qs(urlparse(client.calls[0][0]).query)

    assert query["hl"] == [expected_hl]
    assert query["gl"] == [expected_gl]
    assert query["ceid"] == [expected_ceid]


def test_news_sources_are_selected_to_match_the_interface_language():
    # Euronews' public RSS endpoint currently rejects server requests with HTTP 406.
    assert news.NEWS_RSS_FEEDS_BY_LANGUAGE["pt"] == ("un_news_pt", "africanews", "bbc_world")
    assert news.NEWS_RSS_FEEDS_BY_LANGUAGE["en"] == ("bbc_world", "africanews", "le_monde_africa", "npr")
    assert news.NEWS_RSS_FEEDS_BY_LANGUAGE["es"] == ("elpais_es", "africanews")


def test_public_rss_feed_responding_with_html_is_reported_as_invalid_xml():
    client = StubClient(httpx.Response(200, text="<html>page</html>", headers={"content-type": "text/html"}))
    result = asyncio.run(news.buscar_rss(client, "africanews", "https://example.org/rss", "latest", 5))

    assert result == {"estado": "erro", "artigos": [], "codigo": "rss_invalido"}


def test_gdelt_rate_limit_and_non_json_responses_are_distinguished():
    rate_limited = StubClient(httpx.Response(429, text="rate limited"))
    result_429 = asyncio.run(news._fetch_articles(rate_limited, "gdelt", "https://example.org", {}, "articles", 5))
    non_json = StubClient(httpx.Response(200, text="not json"))
    result_invalid = asyncio.run(news._fetch_articles(non_json, "gdelt", "https://example.org", {}, "articles", 5))

    assert result_429["codigo"] == "limite_de_pedidos"
    assert result_invalid["codigo"] == "resposta_invalida"


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [(401, "chave_invalida"), (403, "chave_invalida"), (404, "endpoint_nao_encontrado"), (429, "limite_de_pedidos"), (500, "servico_indisponivel")],
)
def test_provider_http_statuses_have_distinct_diagnostics(status_code, expected):
    client = StubClient(httpx.Response(status_code, json={"error": "upstream"}))
    result = asyncio.run(news._fetch_articles(client, "gnews", "https://example.org/api", {}, "articles", 5, api_key="configured-key"))
    assert result["codigo"] == expected


def test_provider_timeout_and_invalid_article_url_are_rejected():
    client = StubClient(httpx.TimeoutException("timeout"))
    timed_out = asyncio.run(news._fetch_articles(client, "gdelt", "https://example.org/api", {}, "articles", 5))
    invalid = news._normalize_article({"title": "Invalid", "url": "javascript:alert(1)"}, "gdelt")
    assert timed_out["codigo"] == "timeout"
    assert invalid is None


def test_optional_provider_without_key_is_explicitly_not_configured():
    client = StubClient(httpx.Response(200, json={"articles": []}))
    result = asyncio.run(news.buscar_gnews(client, "tecnologia", "ao", 5, ""))

    assert result["estado"] == "nao_configurado"
    assert client.calls == []


def test_gnews_uses_key_header_and_supported_portuguese_search_params():
    response = httpx.Response(200, json={"articles": [{
        "source": {"name": "Publicação"}, "title": "Notícia sobre Angola",
        "url": "https://example.org/story", "publishedAt": "2026-11-30T10:00:00Z",
    }]})
    client = StubClient(response)
    result = asyncio.run(news.buscar_gnews(client, "tecnologia", "ao", 3, "test-key"))

    assert result["estado"] == "ok"
    assert client.calls[0][0] == news.GNEWS_URL
    assert client.calls[0][1] == {"q": "tecnologia", "lang": "pt", "max": 3}
    assert client.calls[0][2] == {"X-Api-Key": "test-key"}


def test_connectivity_diagnostic_identifies_dns_failure_without_network():
    async def fail_dns(*_args, **_kwargs):
        raise __import__("socket").gaierror("no route")

    async def fail_connection(*_args, **_kwargs):
        raise OSError("no route")

    async def fail_http(*_args, **_kwargs):
        raise httpx.ConnectError("no route")

    with patch("backend.app.news.asyncio.to_thread", new=fail_dns), patch("backend.app.news.asyncio.open_connection", new=fail_connection), patch("backend.app.news.httpx.AsyncClient.get", new=fail_http):
        result = asyncio.run(news.diagnosticar_fornecedor("bbc_world", timeout_seconds=0.1))

    assert result["status"] == "unavailable"
    assert result["dns"] == "failure"
    assert result["direct_connection"] == "failure"
    assert result["error"] == "http_connection_failure"


def test_http_client_success_overrides_failed_direct_tls_probe():
    async def direct_ok(*_args, **_kwargs):
        writer = type("Writer", (), {"close": lambda self: None, "wait_closed": AsyncMock()})()
        return AsyncMock(), writer

    async def fail_tls(*_args, **_kwargs):
        raise asyncio.TimeoutError()

    response = httpx.Response(200, text="<rss><channel><item><title>Headline</title><link>https://example.org/story</link></item></channel></rss>")
    async def direct_then_tls(*args, **kwargs):
        return await fail_tls() if kwargs.get("ssl") else await direct_ok()

    with patch("backend.app.news.asyncio.to_thread", new=AsyncMock(return_value=[(None, None, None, None, None)])), patch("backend.app.news.asyncio.open_connection", new=direct_then_tls), patch("backend.app.news.httpx.AsyncClient.get", new=AsyncMock(return_value=response)):
        result = asyncio.run(news.diagnosticar_fornecedor("bbc_world", timeout_seconds=0.1))

    assert result["status"] == "operational"
    assert result["direct_tls"] == "timeout"
    assert result["tls"] == "success_via_http_client"
    assert result["http_status"] == 200
    assert result["articles_received"] == 1


def test_publication_dates_are_normalized_to_iso_and_invalid_dates_are_omitted():
    gdelt = news._normalize_article({"domain": "example.org", "title": "A", "url": "https://example.org/a", "seendate": "20261130T100000Z"}, "gdelt")
    invalid = news._normalize_article({"domain": "example.org", "title": "B", "url": "https://example.org/b", "seendate": "not-a-date"}, "gdelt")
    assert gdelt["publishedAt"] == "2026-11-30T10:00:00+00:00"
    assert "publishedAt" in invalid and invalid["publishedAt"] is None


def test_news_search_cache_and_stale_fallback_keep_real_articles():
    news._NEWS_CACHE.clear()
    news._PROVIDER_HEALTH.clear()
    calls = []
    rss = b"<rss><channel><item><title>Noticia publicada</title><link>https://example.org/story</link><description>Resumo</description><pubDate>Mon, 30 Nov 2026 10:00:00 GMT</pubDate><source>Fonte</source></item></channel></rss>"

    async def successful_get(self, url, params=None, headers=None):
        calls.append(url)
        return httpx.Response(200, content=rss, headers={"content-type": "application/rss+xml"})

    with patch("backend.app.news.httpx.AsyncClient.get", new=successful_get):
        first = asyncio.run(news.pesquisar_noticias_na_hora("latest", "ao", 5, "", "", "", True))
        calls_after_first = len(calls)
        second = asyncio.run(news.pesquisar_noticias_na_hora("latest", "ao", 5, "", "", ""))

    assert len(calls) == calls_after_first
    assert second["cache"]["hit"] is True
    assert set(first["provedores"]) == {*news.NEWS_RSS_FEEDS_BY_LANGUAGE["pt"], "google_news_rss"}
    assert first["provedores"]["un_news_pt"]["quantidade_artigos"] == 1
    assert first["provedores"]["bbc_world"]["estado"] == "ok"
    assert first["idioma"] == "pt"
    assert len(first["artigos"]) == 1

    async def failed_get(self, url, params=None, headers=None):
        return httpx.Response(503, text="upstream unavailable")

    with patch("backend.app.news.httpx.AsyncClient.get", new=failed_get):
        stale = asyncio.run(news.pesquisar_noticias_na_hora("latest", "ao", 5, "", "", "", True))
    assert stale["cache"]["expirado"] is True
    assert stale["provedores"]["cache"]["artigos"]


def test_openai_insight_is_cached_and_transient_failure_is_labeled_as_fallback():
    from backend.app.main import _NEWS_INSIGHT_CACHE

    _NEWS_INSIGHT_CACHE.clear()
    client = TestClient(app)
    payload = {"tema": "notícias exemplo", "artigos": [{"titulo": "Título demonstrativo", "fonte": "Fonte", "data_publicacao": "2026-11-30"}]}
    generated = {"sintese": "Síntese baseada na manchete recebida.", "sinais": [], "lacunas": [], "limitacoes": "Manchetes não verificam factos."}
    ai_call = AsyncMock(return_value=generated)
    with patch.object(settings, "openai_api_key", "configured-test-key"), patch.object(settings, "openai_model", "model-test"), patch("backend.app.main.analyze_news_headlines_with_openai", new=ai_call):
        first = client.post("/api/news/insights", json=payload)
        second = client.post("/api/news/insights", json=payload)
    assert first.status_code == 200 and first.json()["provider"] == "OpenAI"
    assert second.json()["cache_hit"] is True
    assert ai_call.await_count == 1

    failed = AsyncMock(side_effect=GeminiServiceError(504, "openai_timeout"))
    with patch.object(settings, "openai_api_key", "configured-test-key"), patch.object(settings, "openai_model", "model-test"), patch("backend.app.main.analyze_news_headlines_with_openai", new=failed):
        fallback = client.post("/api/news/insights", json={**payload, "tema": "outra pesquisa"})
    assert fallback.status_code == 200
    assert fallback.json()["contingencia"] is True
    assert "contingencia" in fallback.json()["provider"]
