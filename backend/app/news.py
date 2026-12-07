import asyncio
import copy
import html
import logging
import random
import re
import socket
import ssl
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx
from pydantic import ValidationError

from .schemas import NewsSearchRequest
from .http_client import system_ssl_context
from .config import get_settings


GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
NEWSDATA_URL = "https://newsdata.io/api/2/news"
GNEWS_URL = "https://gnews.io/api/v4/search"
GNEWS_HEADLINES_URL = "https://gnews.io/api/v4/top-headlines"
NEWSAPI_URL = "https://newsapi.org/v2/everything"
NEWSAPI_HEADLINES_URL = "https://newsapi.org/v2/top-headlines"
EURONEWS_RSS_URL = "https://pt.euronews.com/rss?format=mrss&level=theme&name=news"
GOOGLE_NEWS_RSS_URL = "https://news.google.com/rss/search"
NEWS_RSS_FEEDS = {
    "euronews": ("Euronews Portugal", EURONEWS_RSS_URL),
    "bbc_world": ("BBC News Mundo", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    "un_news_pt": ("ONU News Portugues", "https://news.un.org/feed/subscribe/pt/news/all/rss.xml"),
    "africanews": ("Africanews", "https://www.africanews.com/feed/"),
    "le_monde_africa": ("Le Monde Africa", "https://www.lemonde.fr/en/le-monde-africa/rss_full.xml"),
    "npr": ("NPR News", "https://feeds.npr.org/1001/rss.xml"),
    "elpais_es": ("EL PAÍS (Español)", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada"),
}

NEWS_RSS_FEEDS_BY_LANGUAGE = {
    # Euronews' public RSS endpoint currently rejects server requests with HTTP 406.
    # Keep it available for diagnostics, but do not block the Portuguese feed search on it.
    "pt": ("un_news_pt", "africanews", "bbc_world"),
    "en": ("bbc_world", "africanews", "le_monde_africa", "npr"),
    "es": ("elpais_es", "africanews"),
}

TOPIC_FEED_QUERIES = {
    "cybersecurity": {
        "pt": "cibersegurança OR phishing OR ransomware OR fraude online OR roubo de identidade OR cibercrime OR hackathon",
        "en": "cybersecurity OR phishing OR ransomware OR online fraud OR identity theft OR cybercrime OR hackathon",
        "es": "ciberseguridad OR phishing OR ransomware OR fraude online OR robo de identidad OR ciberdelito OR hackathon",
    },
    "hackathons": {
        "pt": "hackathon OR hackathons OR maratona de programação OR competição de programação",
        "en": "hackathon OR hackathons OR coding competition OR programming competition",
        "es": "hackathon OR hackathons OR maratón de programación OR concurso de programación",
    },
}

_NEWS_CACHE: dict[tuple[str, str, str, int], tuple[float, dict[str, Any]]] = {}
_PROVIDER_HEALTH: dict[str, dict[str, Any]] = {}
logger = logging.getLogger("ektheto.news")

NEWS_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "pesquisar_noticias_na_hora",
            "description": "Consulta feeds RSS publicos e Google News e devolve manchetes com links originais.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tema": {
                        "type": "string",
                        "minLength": 2,
                        "maxLength": 200,
                        "description": "Tema ou palavras-chave da pesquisa.",
                    },
                    "pais": {
                        "type": "string",
                        "enum": ["ao", "br", "pt", "world"],
                        "default": "ao",
                        "description": "Pais da pesquisa: Angola, Brasil, Portugal ou World.",
                    },
                    "idioma": {
                        "type": "string",
                        "enum": ["pt", "en", "es"],
                        "default": "pt",
                        "description": "Idioma das fontes e da edição de notícias.",
                    },
                    "limite": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 30,
                        "default": 15,
                        "description": "Número máximo de artigos por fonte.",
                    },
                },
                "required": ["tema"],
                "additionalProperties": False,
            },
        },
    }
]


def summarize_headlines_without_model(tema: str, articles: list[dict[str, str | None]], idioma: str = "pt") -> dict[str, Any]:
    """Return a transparent, extractive fallback when the language model is unavailable."""
    stop_words = {
        "para", "sobre", "entre", "pela", "pelas", "pelo", "pelos", "como", "mais", "menos",
        "esta", "este", "isso", "essa", "esse", "foram", "será", "são", "ter", "tem", "com",
        "uma", "uns", "umas", "dos", "das", "que", "por", "nos", "nas", "num", "numa", "the",
        "and", "for", "from", "with", "this", "that", "have", "has", "was", "are", "not",
    }
    terms: Counter[str] = Counter()
    for article in articles[:15]:
        tokens = set(re.findall(r"[\wÀ-ÿ]{4,}", str(article.get("titulo", "")).casefold()))
        terms.update(token for token in tokens if token not in stop_words and not token.isdigit())
    top_terms = [term for term, _ in terms.most_common(5)]
    sources = {str(article.get("fonte", "")).strip() for article in articles if article.get("fonte")}
    if top_terms:
        topic_summary = ", ".join(f"{term} ({terms[term]} título(s))" for term in top_terms[:4])
        summary = (
            f"A pesquisa «{tema[:120]}» encontrou {len(articles)} manchete(s) de {len(sources)} fonte(s). "
            f"Nos títulos, os termos que mais se repetem são: {topic_summary}. "
            "Isto é apenas uma leitura automática dos títulos disponíveis."
        )
        signals = [f"«{term}» aparece em {count} manchete(s)." for term, count in terms.most_common(5)]
    else:
        summary = (
            f"A pesquisa «{tema[:120]}» encontrou {len(articles)} manchete(s), mas os títulos não permitem "
            "identificar temas recorrentes com confiança."
        )
        signals = []
    locale = idioma if idioma in {"pt", "en", "es"} else "pt"
    if locale == "en":
        summary = (f'The search "{tema[:120]}" found {len(articles)} headline(s) from {len(sources)} source(s). '
                   + ", ".join(f"{term} ({terms[term]} headlines)" for term in top_terms[:4])
                   + ". This is only an automated reading of the available headlines.") if top_terms else f'The search "{tema[:120]}" found {len(articles)} headline(s), but they do not provide enough evidence to identify recurring topics confidently.'
        signals = [f'"{term}" appears in {count} headline(s).' for term, count in terms.most_common(5)]
        gaps = ["Read the full reports and the evidence they present.", "Check the claim against independent sources."]
        limitations = "Local fallback based only on headlines and source names; it is not an AI answer or a fact check."
    elif locale == "es":
        summary = (f'La búsqueda "{tema[:120]}" encontró {len(articles)} titular(es) de {len(sources)} fuente(s). '
                   + ", ".join(f"{term} ({terms[term]} titulares)" for term in top_terms[:4])
                   + ". Es solo una lectura automática de los titulares disponibles.") if top_terms else f'La búsqueda "{tema[:120]}" encontró {len(articles)} titular(es), pero no hay información suficiente para identificar temas recurrentes con confianza.'
        signals = [f'"{term}" aparece en {count} titular(es).' for term, count in terms.most_common(5)]
        gaps = ["Leer las noticias completas y las pruebas que presentan.", "Contrastar la afirmación con fuentes independientes."]
        limitations = "Resumen local basado solo en titulares y fuentes; no es una respuesta de IA ni una verificación de hechos."
    else:
        gaps = [
            "Ler o conteúdo integral e as provas apresentadas por cada publicação.",
            "Confirmar a afirmação da pesquisa com fontes independentes.",
        ]
        limitations = "Resumo local baseado apenas em títulos e fontes; não é uma resposta de IA nem uma verificação dos factos."
    return {
        "sintese": summary[:1200],
        "sinais": signals,
        "lacunas": gaps,
        "limitacoes": limitations,
    }


class NewsServiceError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _provider_result(state: str, articles: list[dict[str, str]] | None = None, code: str | None = None):
    result: dict[str, Any] = {"estado": state, "artigos": articles or []}
    if code:
        result["codigo"] = code
    return result


def _record_provider_outcome(name: str, result: dict[str, Any]) -> None:
    health = _PROVIDER_HEALTH.setdefault(name, {"failures": 0, "last_successful_at": None})
    health["last_checked_at"] = datetime.now(timezone.utc).isoformat()
    health["last_state"] = result.get("estado")
    health["last_error"] = result.get("codigo")
    health["last_http_status"] = result.get("http_status")
    health["last_latency_ms"] = result.get("request_latency_ms", result.get("latencia_ms"))
    health["last_article_count"] = len(result.get("artigos", []))
    if result.get("estado") == "ok":
        health["last_successful_at"] = health["last_checked_at"]


def _attach_provider_history(name: str, result: dict[str, Any]) -> dict[str, Any]:
    health = _PROVIDER_HEALTH.get(name, {})
    result.update({
        "ultima_resposta_bem_sucedida": health.get("last_successful_at"),
        "ultima_verificacao": health.get("last_checked_at"),
        "http_status": result.get("http_status", health.get("last_http_status")),
    })
    return result


def news_sources_status() -> dict[str, Any]:
    names = {**{key: value[0] for key, value in NEWS_RSS_FEEDS.items()}, "google_news_rss": "Google News - Angola e fontes locais"}
    result = []
    for provider, name in names.items():
        health = _PROVIDER_HEALTH.get(provider)
        if not health:
            state = "nao_verificado"
        else:
            state = health.get("last_state", "nao_verificado")
        result.append({
            "provider": provider,
            "name": name,
            "status": state,
            "last_checked_at": health.get("last_checked_at") if health else None,
            "last_successful_at": health.get("last_successful_at") if health else None,
            "http_status": health.get("last_http_status") if health else None,
            "response_time_ms": health.get("last_latency_ms") if health else None,
            "articles_received": health.get("last_article_count", 0) if health else 0,
            "error": health.get("last_error") if health else None,
        })
    return {"sources": result}


def _clean_rss_text(value: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", value)).strip()
    repaired: list[str] = []
    index = 0
    while index < len(text):
        current = ord(text[index])
        if current in {0xC2, 0xC3} and index + 1 < len(text):
            following = ord(text[index + 1])
            if 0x80 <= following <= 0xBF:
                try:
                    repaired.append(bytes((current, following)).decode("utf-8"))
                    index += 2
                    continue
                except UnicodeDecodeError:
                    pass
        repaired.append(text[index])
        index += 1
    text = "".join(repaired)
    return re.sub(r"\s+", " ", text)


def _normalize_article(article: Any, provider: str) -> dict[str, str] | None:
    if not isinstance(article, dict):
        return None

    if provider == "gdelt":
        source = article.get("domain")
        title = article.get("title")
        url = article.get("url")
        published_at = article.get("seendate")
    elif provider == "newsdata":
        source_data = article.get("source")
        source = (source_data.get("name") if isinstance(source_data, dict) else None) or article.get("source_name") or article.get("source_id")
        title = article.get("title")
        url = article.get("url") or article.get("link")
        published_at = article.get("published_at") or article.get("pubDate")
    else:
        source_data = article.get("source")
        source = source_data.get("name") if isinstance(source_data, dict) else None
        title = article.get("title")
        url = article.get("url")
        published_at = article.get("publishedAt")

    if not isinstance(title, str) or not title.strip() or not isinstance(url, str):
        return None
    parsed_url = urlparse(url)
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        return None
    if not isinstance(source, str) or not source.strip():
        source = parsed_url.netloc
    description = article.get("description")
    image_url = article.get("image_url") or article.get("urlToImage")
    media = article.get("media")
    if not image_url and isinstance(media, dict):
        image_url = media.get("image_url")
    if isinstance(image_url, str):
        image_parts = urlparse(image_url)
        if image_parts.scheme not in {"http", "https"} or not image_parts.netloc:
            image_url = None
    published_value = _normalize_publication_date(published_at)
    normalized = {
        "fonte": source, "titulo": title, "url": url,
        "id": f"{provider}:{url}", "title": title, "description": description if isinstance(description, str) else None,
        "imageUrl": image_url if isinstance(image_url, str) else None,
        "sourceName": source, "sourceDomain": parsed_url.netloc,
        "publishedAt": published_value, "language": article.get("language") or "pt",
        "country": article.get("country") or None, "provider": provider,
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
    }
    if published_value:
        normalized["data_publicacao"] = published_value
    return normalized


def _normalize_publication_date(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if re.fullmatch(r"\d{8}T\d{6}Z", raw):
        try:
            return datetime.strptime(raw, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return parsed.isoformat()
        return parsed.astimezone(timezone.utc).isoformat()
    except ValueError:
        try:
            return parsedate_to_datetime(raw).astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError):
            return None


async def _fetch_articles(
    client: httpx.AsyncClient,
    provider: str,
    url: str,
    params: dict[str, Any],
    articles_field: str,
    limit: int,
    api_key: str | None = None,
    key_parameter: str | None = None,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    if api_key is not None and not api_key.strip():
        return _provider_result("nao_configurado")

    request_params = dict(params)
    if api_key and key_parameter:
        request_params[key_parameter] = api_key

    started = time.perf_counter()
    try:
        response = await client.get(url, params=request_params, headers=headers)
    except httpx.TimeoutException:
        return _provider_result("erro", code="timeout")
    except httpx.RequestError:
        return _provider_result("erro", code="indisponivel")

    if response.status_code == 429:
        result = _provider_result("erro", code="limite_de_pedidos")
        result["http_status"] = response.status_code
        return result
    if response.status_code == 404:
        result = _provider_result("erro", code="endpoint_nao_encontrado")
        result["http_status"] = response.status_code
        return result
    if response.status_code == 408:
        result = _provider_result("erro", code="timeout")
        result["http_status"] = response.status_code
        return result
    if response.status_code == 403 and api_key is None:
        result = _provider_result("erro", code="acesso_negado")
        result["http_status"] = response.status_code
        return result
    if response.status_code in {401, 403}:
        result = _provider_result("erro", code="chave_invalida")
        result["http_status"] = response.status_code
        return result
    if response.status_code in {400, 422}:
        result = _provider_result("erro", code="pedido_rejeitado")
        result["http_status"] = response.status_code
        return result
    if response.status_code != 200:
        result = _provider_result("erro", code="servico_indisponivel")
        result["http_status"] = response.status_code
        return result
    try:
        payload = response.json()
    except ValueError:
        result = _provider_result("erro", code="resposta_invalida")
        result["http_status"] = response.status_code
        return result
    if not isinstance(payload, dict) or payload.get("status") == "error":
        result = _provider_result("erro", code="resposta_invalida")
        result["http_status"] = response.status_code
        return result

    articles = payload.get(articles_field)
    if not isinstance(articles, list):
        result = _provider_result("erro", code="resposta_invalida")
        result["http_status"] = response.status_code
        return result
    normalized = [
        normalized_article
        for article in articles
        if (normalized_article := _normalize_article(article, provider)) is not None
    ]
    result = _provider_result("ok" if normalized else "degradado", normalized[:limit])
    result.update({
        "http_status": response.status_code,
        "http_status": response.status_code,
        "latencia_ms": round((time.perf_counter() - started) * 1000),
        "quantidade_artigos": len(normalized[:limit]),
        "verificado_em": datetime.now(timezone.utc).isoformat(),
    })
    if not normalized:
        result["codigo"] = "sem_artigos_validos"
    return result


async def buscar_gdelt(
    client: httpx.AsyncClient,
    tema: str,
    limite: int,
) -> dict[str, Any]:
    return await _fetch_articles(
        client,
        "gdelt",
        GDELT_URL,
        {
            "query": (f"{tema} " if tema.strip().casefold() != "latest" else "") + "sourcelang:portuguese",
            "mode": "ArtList",
            "maxrecords": limite,
            "format": "json",
            "sort": "DateDesc",
            "timespan": "1d",
        },
        "articles",
        limite,
    )


async def buscar_newsdata(
    client: httpx.AsyncClient,
    tema: str,
    pais: str,
    limite: int,
    api_key: str,
) -> dict[str, Any]:
    return await _fetch_articles(
        client,
        "newsdata",
        NEWSDATA_URL,
        {"q": tema, **({"country": pais.lower()} if pais != "world" else {}), "language": "pt", "size": limite},
        "results",
        limite,
        api_key=api_key,
        key_parameter="apikey",
    )


async def buscar_gnews(
    client: httpx.AsyncClient,
    tema: str,
    pais: str,
    limite: int,
    api_key: str,
) -> dict[str, Any]:
    if not api_key.strip():
        return _provider_result("nao_configurado")
    latest = tema.strip().casefold() == "latest"
    return await _fetch_articles(
        client,
        "gnews",
        GNEWS_HEADLINES_URL if latest else GNEWS_URL,
        ({**({"country": pais} if pais in {"br", "pt"} else {}), "lang": "pt" if pais != "world" else "en", "max": limite} if latest else {"q": "Angola" if tema.strip().casefold() == "latest" else tema, "lang": "pt", "max": limite}),
        "articles",
        limite,
        api_key=api_key,
        headers={"X-Api-Key": api_key.strip()} if api_key.strip() else None,
    )


async def buscar_newsapi(
    client: httpx.AsyncClient,
    tema: str,
    pais: str,
    limite: int,
    api_key: str,
) -> dict[str, Any]:
    if not api_key.strip():
        return _provider_result("nao_configurado")
    latest = tema.strip().casefold() == "latest"
    country_codes = {"br": "br", "pt": "pt"}
    use_headlines = latest and pais in country_codes
    return await _fetch_articles(
        client,
        "newsapi",
        NEWSAPI_HEADLINES_URL if use_headlines else NEWSAPI_URL,
        ({"country": country_codes[pais], "pageSize": limite} if use_headlines else {"q": ("world news" if pais == "world" else "Angola") if latest else tema, "language": "pt", "sortBy": "publishedAt", "pageSize": limite}),
        "articles",
        limite,
        api_key=api_key,
        headers={"X-Api-Key": api_key} if api_key.strip() else None,
    )


async def buscar_rss(
    client: httpx.AsyncClient,
    provider: str,
    url: str,
    tema: str,
    limite: int,
) -> dict[str, Any]:
    """Fetch a public RSS feed and return attributed, linked headlines only."""
    started = time.perf_counter()
    try:
        response = await client.get(url, headers={"Accept": "application/rss+xml, application/xml, text/xml"})
    except httpx.TimeoutException:
        return _provider_result("erro", code="timeout")
    except httpx.RequestError:
        return _provider_result("erro", code="indisponivel")
    if response.status_code == 429:
        return {**_provider_result("erro", code="limite_de_pedidos"), "http_status": 429}
    if response.status_code == 404:
        return {**_provider_result("erro", code="endpoint_nao_encontrado"), "http_status": 404}
    if response.status_code == 408:
        return {**_provider_result("erro", code="timeout"), "http_status": 408}
    if response.status_code != 200:
        return {**_provider_result("erro", code="servico_indisponivel"), "http_status": response.status_code}
    try:
        root = ET.fromstring(response.content)
    except ET.ParseError:
        return _provider_result("erro", code="rss_invalido")
    if root.tag.rsplit("}", 1)[-1].casefold() not in {"rss", "rdf", "feed"}:
        return _provider_result("erro", code="rss_invalido")

    stop_words = {"latest", "noticias", "notÃcias", "sobre", "para", "com", "the", "and", "or", "angola", "brasil", "portugal", "de", "do", "da", "em", "no", "na", "os", "as", "e", "a", "o", "ou", "por"}
    query_groups = [] if tema.strip().casefold() == "latest" else [
        {word.casefold() for word in re.findall(r"[\wÀ-ÿ]{2,}", group) if word.casefold() not in stop_words}
        for group in re.split(r"\s+OR\s+", tema, flags=re.IGNORECASE)
    ]
    query_groups = [group for group in query_groups if group]
    items: list[tuple[float, dict[str, str]]] = []
    for item in root.findall(".//item")[:100]:
        title = _clean_rss_text(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        parsed_url = urlparse(link)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            continue
        description = _clean_rss_text(item.findtext("description") or "")
        searchable = f"{title} {description}".casefold()
        if query_groups and not any(
            any(re.search(rf"(?<!\w){re.escape(word)}(?!\w)", searchable) for word in group)
            for group in query_groups
        ):
            continue
        published_at = (item.findtext("pubDate") or "").strip()
        try:
            published_datetime = parsedate_to_datetime(published_at)
            timestamp = published_datetime.timestamp()
            published_iso = published_datetime.astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError):
            timestamp = 0
            published_iso = None
        source = _clean_rss_text(item.findtext("source") or "") or parsed_url.netloc
        image_url = None
        for media_node in item.iter():
            if media_node.tag.rsplit("}", 1)[-1] in {"thumbnail", "content"}:
                candidate = media_node.attrib.get("url")
                candidate_url = urlparse(candidate or "")
                if candidate_url.scheme in {"http", "https"} and candidate_url.netloc:
                    image_url = candidate
                    break
        article = _normalize_article({
            "source": {"name": source[:160]}, "title": title[:300], "url": link,
            "description": description[:1000] or None,
            "publishedAt": published_iso,
            "urlToImage": image_url,
        }, provider)
        if not article:
            continue
        if published_at:
            article["data_publicacao"] = published_iso or published_at[:40]
        items.append((timestamp, article))
    items.sort(key=lambda pair: pair[0], reverse=True)
    articles = [article for _, article in items[:limite]]
    result = _provider_result("ok", articles)
    result.update({
        "description": "Feed responsivo, sem artigos correspondentes" if not articles else None,
        "quantidade_artigos": len(articles),
        "latencia_ms": round((time.perf_counter() - started) * 1000),
        "verificado_em": datetime.now(timezone.utc).isoformat(),
    })
    if result.get("description") is None:
        result.pop("description", None)
    return result


async def buscar_google_news_rss(
    client: httpx.AsyncClient,
    tema: str,
    pais: str,
    limite: int,
    idioma: str = "pt",
) -> dict[str, Any]:
    for topic, localized_query in TOPIC_FEED_QUERIES.items():
        if topic in tema.casefold():
            tema = localized_query[idioma if idioma in localized_query else "pt"]
            break
    localized_countries = {
        "pt": {"ao": "Angola", "br": "Brasil", "pt": "Portugal", "world": "Mundo"},
        "en": {"ao": "Angola", "br": "Brazil", "pt": "Portugal", "world": "World"},
        "es": {"ao": "Angola", "br": "Brasil", "pt": "Portugal", "world": "Mundo"},
    }
    editions = {
        "pt": {"ao": ("AO", "AO:pt-PT", "pt-PT"), "br": ("BR", "BR:pt-BR", "pt-BR"), "pt": ("PT", "PT:pt-PT", "pt-PT"), "world": ("PT", "PT:pt-PT", "pt-PT")},
        "en": {"ao": ("AO", "AO:en", "en-AO"), "br": ("BR", "BR:en", "en-BR"), "pt": ("PT", "PT:en", "en-PT"), "world": ("US", "US:en", "en-US")},
        "es": {"ao": ("AO", "AO:es", "es-AO"), "br": ("BR", "BR:es", "es-BR"), "pt": ("PT", "PT:es", "es-PT"), "world": ("ES", "ES:es", "es-ES")},
    }
    language_key = idioma if idioma in editions else "pt"
    gl, ceid, locale = editions[language_key].get(pais, editions[language_key]["ao"])
    country_name = localized_countries[language_key].get(pais, "Angola")
    query = country_name if tema.strip().casefold() == "latest" else f"{tema} {country_name}"
    url = f"{GOOGLE_NEWS_RSS_URL}?{urlencode({'q': query, 'hl': locale, 'gl': gl, 'ceid': ceid})}"
    result = await buscar_rss(client, "google_news_rss", url, tema, limite)
    if result.get("estado") == "ok" and not result.get("artigos"):
        # Google News sometimes throttles searches or returns an empty regional
        # result. Keep the exact query first, then fall back to its local topic
        # feed so the page can still offer current, attributed headlines.
        fallback_url = f"{GOOGLE_NEWS_RSS_URL}?{urlencode({'q': country_name, 'hl': locale, 'gl': gl, 'ceid': ceid})}"
        fallback = await buscar_rss(client, "google_news_rss", fallback_url, "latest", limite)
        if fallback.get("artigos"):
            fallback["query_fallback"] = country_name
            return fallback
    return result


async def _run_provider(name: str, semaphore: asyncio.Semaphore, provider_call, *args) -> dict[str, Any]:
    """Run one bounded provider request with a small circuit breaker."""
    now = time.time()
    health = _PROVIDER_HEALTH.setdefault(name, {"failures": 0, "last_successful_at": None})
    if health["failures"] >= 3 and now < health.get("breaker_until", 0):
        result = _provider_result("erro", code="circuito_aberto")
        result.update(_provider_metadata(name, 0, result))
        _record_provider_outcome(name, result)
        return _attach_provider_history(name, result)

    started = time.perf_counter()
    result: dict[str, Any]
    # Feed requests are independent; one slow or dead publisher must not stall
    # the whole briefing or be retried while other sources already have news.
    for attempt in range(1):
        try:
            async with semaphore:
                result = await asyncio.wait_for(provider_call(*args), timeout=7.0)
        except TimeoutError:
            result = _provider_result("erro", code="timeout")
        except Exception as exc:
            # Keep diagnostics useful without leaking exception text or URLs.
            logger.warning("news_provider_adapter_failure provider=%s type=%s", name, type(exc).__name__)
            result = _provider_result("erro", code="erro_interno")
        if result.get("codigo") not in {"timeout", "indisponivel", "servico_indisponivel"} or attempt:
            break
        await asyncio.sleep(0.15 * (2**attempt) + random.uniform(0, 0.1))

    latency = round((time.perf_counter() - started) * 1000)
    if result.get("estado") == "ok":
        health["failures"] = 0
        health.pop("breaker_until", None)
        health["last_successful_at"] = datetime.now(timezone.utc).isoformat()
    elif result.get("estado") == "erro":
        health["failures"] += 1
        if health["failures"] >= 3:
            health["breaker_until"] = time.time() + 60
    elif result.get("estado") == "degradado":
        health["failures"] = 0
        health.pop("breaker_until", None)
    result["request_latency_ms"] = latency
    result.update(_provider_metadata(name, latency, result))
    _record_provider_outcome(name, result)
    return _attach_provider_history(name, result)


def _provider_metadata(name: str, latency_ms: int, result: dict[str, Any]) -> dict[str, Any]:
    health = _PROVIDER_HEALTH.setdefault(name, {"failures": 0, "last_successful_at": None})
    return {
        "verificado_em": datetime.now(timezone.utc).isoformat(),
        "ultima_resposta_bem_sucedida": health.get("last_successful_at"),
        "latencia_ms": latency_ms,
        "quantidade_artigos": len(result.get("artigos", [])),
    }


async def pesquisar_noticias_na_hora(
    tema: str,
    pais: str,
    limite: int,
    newsdata_api_key: str,
    gnews_api_key: str,
    newsapi_api_key: str,
    force_refresh: bool = False,
    config: Any = None,
    idioma: str = "pt",
) -> dict[str, Any]:
    settings = config or get_settings()
    idioma = idioma if idioma in NEWS_RSS_FEEDS_BY_LANGUAGE else "pt"
    search_term = tema
    for topic, queries in TOPIC_FEED_QUERIES.items():
        if topic in tema.casefold():
            search_term = queries[idioma]
            break
    tema = search_term
    cache_key = (" ".join(tema.split()).casefold(), pais, idioma, limite)
    now = time.time()
    cached = _NEWS_CACHE.get(cache_key)
    if cached and not force_refresh and now - cached[0] <= max(0, settings.news_cache_ttl):
        value = copy.deepcopy(cached[1])
        value["cache"] = {"hit": True, "atualizado_em": datetime.fromtimestamp(cached[0], timezone.utc).isoformat()}
        return value

    semaphore = asyncio.Semaphore(max(1, min(settings.news_concurrency, 10)))
    # Public feeds must work even when the host inherits a stale developer proxy.
    # The production worker should not silently route public news through localhost.
    async with httpx.AsyncClient(timeout=min(7.0, max(2.0, settings.news_request_timeout)), follow_redirects=True, verify=system_ssl_context(), trust_env=False, headers={
        "Accept": "application/json, application/rss+xml, application/xml, text/xml",
        "User-Agent": "Mozilla/5.0 (compatible; EKTHETO-News/1.0; +https://ektheto.app)",
    }) as client:
        # Combine language-matched publishers with the selected Google News market.
        selected_feeds = NEWS_RSS_FEEDS_BY_LANGUAGE[idioma]
        feed_names = [*selected_feeds, "google_news_rss"]
        feed_results = await asyncio.gather(*(
            [
                _run_provider(provider, semaphore, buscar_rss, client, provider, NEWS_RSS_FEEDS[provider][1], tema, limite)
                for provider in selected_feeds
            ]
            + [_run_provider("google_news_rss", semaphore, buscar_google_news_rss, client, tema, pais, limite, idioma)]
        ))
    result = {
        "tema": tema,
        "pais": pais,
        "idioma": idioma,
        "provedores": dict(zip(feed_names, feed_results)),
        "cache": {"hit": False},
    }
    all_articles = []
    for value in result["provedores"].values():
        all_articles.extend(value.get("artigos", []))
    if all_articles:
        unique = {article["url"]: article for article in all_articles}
        result["artigos"] = list(unique.values())
    if cached and not any(provider.get("estado") == "ok" for provider in result["provedores"].values()):
        cached_articles = cached[1].get("artigos", [])
        if cached_articles:
            result["provedores"]["cache"] = {
                "estado": "ok", "artigos": copy.deepcopy(cached_articles), "origem": "cache",
                "quantidade_artigos": len(cached_articles), "verificado_em": datetime.now(timezone.utc).isoformat(),
                "ultima_resposta_bem_sucedida": cached[1].get("cache", {}).get("atualizado_em"), "latencia_ms": 0,
            }
            result["artigos"] = copy.deepcopy(cached_articles)
            result["cache"] = {"hit": True, "expirado": True, "atualizado_em": datetime.fromtimestamp(cached[0], timezone.utc).isoformat()}
    cache_timestamp = cached[0] if result.get("cache", {}).get("expirado") and cached else time.time()
    _NEWS_CACHE[cache_key] = (cache_timestamp, copy.deepcopy(result))
    if len(_NEWS_CACHE) > 200:
        oldest = sorted(_NEWS_CACHE, key=lambda key: _NEWS_CACHE[key][0])[:50]
        for key in oldest:
            _NEWS_CACHE.pop(key, None)
    return result


async def diagnosticar_fornecedor(provider: str, timeout_seconds: float = 8.0) -> dict[str, Any]:
    """Bounded diagnostic of DNS, TCP, TLS, HTTP and parser behavior for a fixed provider."""
    definitions = {
        provider: (url, urlparse(url).netloc, "GET", None)
        for provider, (_, url) in NEWS_RSS_FEEDS.items()
    }
    definitions["google_news_rss"] = (
        f"{GOOGLE_NEWS_RSS_URL}?{urlencode({'q':'Angola','hl':'pt-PT','gl':'AO','ceid':'AO:pt-PT'})}",
        "news.google.com", "GET", None,
    )
    now = datetime.now(timezone.utc).isoformat()
    if provider not in definitions:
        return {"provider": provider, "status": "not_configured", "dns": "not_tested", "connection": "not_tested", "tls": "not_tested", "http_status": None, "parsing": "not_tested", "articles_received": 0, "response_time_ms": 0, "checked_at": now, "error": "chave_necessaria_ou_fornecedor_desconhecido"}
    url, hostname, method, params = definitions[provider]
    result = {"provider": provider, "status": "unavailable", "transport": "direct", "dns": "not_tested", "direct_dns": "not_tested", "connection": "not_tested", "direct_connection": None, "tls": "not_tested", "direct_tls": "not_tested", "http_status": None, "parsing": "not_tested", "articles_received": 0, "response_time_ms": 0, "checked_at": now, "error": None}
    started = time.perf_counter()
    try:
        await asyncio.wait_for(asyncio.to_thread(socket.getaddrinfo, hostname, 443, 0, socket.SOCK_STREAM), timeout=timeout_seconds)
        result["dns"] = "success"
        result["direct_dns"] = "success"
    except socket.gaierror:
        result["direct_dns"] = "failure"
        result["error"] = "direct_dns_failure"
    except asyncio.TimeoutError:
        result["direct_dns"] = "timeout"
        result["error"] = "direct_dns_timeout"
    direct_dns_ok = result["direct_dns"] == "success"
    try:
        context = system_ssl_context()
        reader, writer = await asyncio.wait_for(asyncio.open_connection(hostname, 443), timeout=timeout_seconds)
        result["direct_connection"] = "success"
        result["connection"] = "success"
        writer.close()
        await writer.wait_closed()
    except asyncio.TimeoutError:
        result["direct_connection"] = "timeout"
        result["error"] = "direct_tcp_timeout"
    except OSError:
        result["direct_connection"] = "failure"
        result["error"] = "direct_connection_failure"
    if result["direct_connection"] == "success":
        try:
            context = system_ssl_context()
            reader, writer = await asyncio.wait_for(asyncio.open_connection(hostname, 443, ssl=context, server_hostname=hostname), timeout=timeout_seconds)
            result["tls"] = "success"
            result["direct_tls"] = "success"
            writer.close()
            await writer.wait_closed()
        except ssl.SSLError:
            result["direct_tls"] = "failure"
            result["error"] = "direct_tls_failure"
        except asyncio.TimeoutError:
            result["direct_tls"] = "timeout"
            result["error"] = "direct_tls_timeout"
        except OSError:
            result["direct_tls"] = "failure"
            result["error"] = "direct_tls_connection_failure"
    try:
        async with httpx.AsyncClient(timeout=timeout_seconds, follow_redirects=True, verify=system_ssl_context(), trust_env=False, headers={"User-Agent": "Mozilla/5.0 (compatible; EKTHETO-Diagnostics/1.0)"}) as client:
            response = await client.get(url, params=params)
        result["http_status"] = response.status_code
        # This is the same verified HTTP/TLS client used by the API. A successful
        # response is authoritative even if the separate direct socket probe failed.
        result["dns"] = "success_via_http_client" if not direct_dns_ok else "success"
        result["connection"] = "success_via_http_client"
        result["tls"] = "success_via_http_client"
        if (result.get("error") or "").startswith("direct_"):
            result["error"] = None
        if result["direct_dns"] != "success" and not proxy_configured:
            result["dns"] = result["direct_dns"]
        if result.get("direct_connection") in {"failure", "timeout"} and not proxy_configured:
            result["connection"] = result["direct_connection"]
        if response.status_code != 200:
            result["error"] = "rate_limited" if response.status_code == 429 else "http_error"
            result["status"] = "degraded" if response.status_code == 429 else "unavailable"
        else:
            parsed = ET.fromstring(response.content)
            parsed_items = parsed.findall(".//item")
            result["articles_received"] = sum(bool(_clean_rss_text(item.findtext("title") or "") and (item.findtext("link") or "").startswith(("http://", "https://"))) for item in parsed_items)
            result["parsing"] = "success" if result["articles_received"] else "valid_empty"
            result["status"] = "operational" if result["articles_received"] else "degraded"
    except httpx.TimeoutException:
        result.update(status="unavailable", error="http_timeout")
    except httpx.RequestError:
        result.update(status="unavailable", error="http_connection_failure")
    except (ValueError, ET.ParseError, TypeError):
        result.update(status="degraded", parsing="failure", error="invalid_response_format")
    if result["http_status"] is None:
        if result["direct_dns"] != "success":
            result["dns"] = result["direct_dns"]
        if result.get("direct_connection") in {"failure", "timeout"}:
            result["connection"] = result["direct_connection"]
        if result.get("direct_tls") in {"failure", "timeout"}:
            result["tls"] = result["direct_tls"]
    result["response_time_ms"] = round((time.perf_counter() - started) * 1000)
    return result


async def diagnosticar_fontes() -> dict[str, Any]:
    providers = [*NEWS_RSS_FEEDS, "google_news_rss"]
    public_checks = await asyncio.gather(*(
        diagnosticar_fornecedor(provider)
        for provider in providers
    ))
    return {"checked_at": datetime.now(timezone.utc).isoformat(), "results": public_checks}


async def execute_news_tool(
    name: str,
    arguments: dict[str, Any],
    newsdata_api_key: str,
    gnews_api_key: str,
    newsapi_api_key: str,
    config: Any = None,
) -> dict[str, Any]:
    if name != "pesquisar_noticias_na_hora":
        raise NewsServiceError(404, "news_tool_not_found")
    try:
        request = NewsSearchRequest.model_validate(arguments)
    except ValidationError as exc:
        raise NewsServiceError(422, "invalid_news_arguments") from exc
    return await pesquisar_noticias_na_hora(
        request.tema,
        request.pais,
        request.limite,
        newsdata_api_key,
        gnews_api_key,
        newsapi_api_key,
        config=config,
        idioma=request.idioma,
    )
