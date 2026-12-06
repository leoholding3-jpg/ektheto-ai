import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.site_links import SiteLinkError, inspect_site_link


client = TestClient(app)


def test_site_link_detects_shortener_and_http_without_opening_it():
    result = inspect_site_link("http://bit.ly/example")
    codes = {signal["code"] for signal in result["signals"]}
    assert result["domain"] == "bit.ly"
    assert result["risk_level"] == "attention"
    assert {"unencrypted_http", "shortened_url"} <= codes
    assert "não abre o site" in result["disclaimer"].lower()


def test_site_link_rejects_credentials_and_private_networks():
    with pytest.raises(SiteLinkError, match="site_link_credentials"):
        inspect_site_link("https://user:pass@example.com")
    with pytest.raises(SiteLinkError, match="site_link_not_public"):
        inspect_site_link("http://127.0.0.1/admin")


def test_site_link_endpoint_returns_structural_result():
    response = client.post("/api/analyze-site-link", data={"url": "https://example.com/news"})
    assert response.status_code == 200
    assert response.json()["domain"] == "example.com"
    assert response.json()["risk_level"] == "no_obvious_signals"


def test_site_link_endpoint_rejects_non_site_input():
    response = client.post("/api/analyze-site-link", data={"url": "javascript:alert(1)"})
    assert response.status_code == 422
