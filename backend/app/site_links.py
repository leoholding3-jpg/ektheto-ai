"""Local structural checks for user-submitted website links.

This module never opens the submitted site or sends its URL to a reputation
provider. Its output is a set of URL-format signals, not a reputation verdict.
"""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit


SHORTENER_HOSTS = {
    "bit.ly", "buff.ly", "cutt.ly", "is.gd", "ow.ly", "rb.gy", "t.co",
    "tiny.cc", "tinyurl.com", "shorturl.at", "rebrand.ly",
}
_CONTROL_OR_SPACE = re.compile(r"[\x00-\x20\x7f]")


class SiteLinkError(ValueError):
    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


def inspect_site_link(value: str) -> dict:
    raw = value.strip()
    if not raw or len(raw) > 2_000 or _CONTROL_OR_SPACE.search(raw):
        raise SiteLinkError("site_link_invalid")

    candidate = raw if "://" in raw else f"https://{raw}"
    try:
        parts = urlsplit(candidate)
        hostname = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise SiteLinkError("site_link_invalid") from exc

    if parts.scheme not in {"http", "https"} or not hostname:
        raise SiteLinkError("site_link_invalid")
    if parts.username is not None or parts.password is not None:
        raise SiteLinkError("site_link_credentials")

    host = hostname.rstrip(".").casefold()
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is None:
        try:
            ascii_host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise SiteLinkError("site_link_invalid") from exc
        labels = ascii_host.split(".")
        if len(labels) < 2 or any(not label or len(label) > 63 for label in labels):
            raise SiteLinkError("site_link_invalid")
        if any(not re.fullmatch(r"[a-z0-9-]+", label) or label.startswith("-") or label.endswith("-") for label in labels):
            raise SiteLinkError("site_link_invalid")
    else:
        ascii_host = host
        if not address.is_global:
            raise SiteLinkError("site_link_not_public")

    signals: list[dict[str, str]] = []
    def add(level: str, code: str, message: str) -> None:
        signals.append({"level": level, "code": code, "message": message})

    if parts.scheme == "http":
        add("attention", "unencrypted_http", "A ligação usa HTTP e não protege o tráfego em trânsito.")
    if address is not None:
        add("caution", "ip_address_host", "O destino usa um endereço IP em vez de um nome de domínio.")
    if any(label.startswith("xn--") for label in ascii_host.split(".")):
        add("caution", "punycode_domain", "O domínio contém uma etiqueta IDN codificada; confirma cuidadosamente a grafia do endereço.")
    if ascii_host in SHORTENER_HOSTS:
        add("attention", "shortened_url", "O domínio encurta ligações e oculta o destino final antes de o abrires.")
    if len(ascii_host.split(".")) >= 5:
        add("attention", "many_subdomains", "O endereço tem vários subdomínios; confirma qual é o domínio principal.")
    if port is not None and port not in {80, 443}:
        add("attention", "unusual_port", "A ligação usa uma porta fora do padrão web habitual.")

    high_count = sum(item["level"] == "caution" for item in signals)
    attention_count = sum(item["level"] == "attention" for item in signals)
    level = "caution" if high_count else "attention" if attention_count else "no_obvious_signals"
    normalized = urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))
    return {
        "url": normalized,
        "domain": ascii_host,
        "scheme": parts.scheme,
        "risk_level": level,
        "signals": signals,
        "disclaimer": "Esta leitura verifica apenas a estrutura do endereço. Não abre o site, não consulta listas de reputação e não confirma que a página seja segura.",
    }
