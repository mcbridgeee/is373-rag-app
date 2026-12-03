"""Foundation checks pass without claiming that student features are finished."""

import json

import pytest

from app import branding


def test_home_and_health_are_real_routes(client):
    """The starting page runs through FastAPI and references real local assets."""
    page = client.get("/")
    assert page.status_code == 200
    assert '<html lang="en">' in page.text
    assert 'href="/static/site.css?v=' in page.text
    assert client.get("/static/site.css").status_code == 200
    assert client.get("/static/logo.svg").status_code == 200
    assert client.get("/docs").status_code == 200
    assert "cdn.jsdelivr" not in client.get("/docs").text
    assert "/health" in client.get("/openapi.json").json()["paths"]
    health = client.get("/health").json()
    assert health["status"] == "ok" and health["mode"] == "development"
    assert health["sessions"] == 6
    assert health["chunks"]["exchange"] > 0 and health["chunks"]["fixed"] > 0
    assert health["startup_import"] == {"added": 6}


def test_restart_keeps_data_and_repeat_import_changes_nothing(settings):
    """A second start on the same data folder imports nothing and keeps every chunk."""
    from fastapi.testclient import TestClient
    from app.main import create_app

    def start():
        with TestClient(create_app(settings), base_url=settings.origin) as browser:
            return browser.get("/health").json()

    first, second = start(), start()
    assert first["startup_import"] == {"added": 6}
    assert second["startup_import"] == {"unchanged": 6}
    assert second["chunks"] == first["chunks"] and second["sessions"] == 6


def test_unknown_route_and_security_headers(client):
    """A working homepage must not make unknown routes or framing acceptable."""
    assert client.get("/not-a-feature").status_code == 404
    response = client.get("/")
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"


def test_brand_text_is_escaped(client, tmp_path, monkeypatch):
    """Content is data, not a route for an HTML script to execute."""
    brand = branding.load_brand()
    brand["summary"] = '<script>alert("never")</script>'
    path = tmp_path / "brand.json"
    path.write_text(json.dumps(brand))
    monkeypatch.setattr(branding, "BRAND_FILE", path)
    response = client.get("/login")
    assert "<script>alert" not in response.text
    assert "&lt;script&gt;" in response.text


def test_css_tokens_reject_executable_syntax(tmp_path, monkeypatch):
    """Only expected color values enter the generated CSS."""
    brand = branding.load_brand()
    brand["palette"]["accent"] = "red;} body{background:url(https://other.invalid)"
    path = tmp_path / "brand.json"
    path.write_text(json.dumps(brand))
    monkeypatch.setattr(branding, "BRAND_FILE", path)
    with pytest.raises(ValueError, match="six-digit"):
        branding.stylesheet()
