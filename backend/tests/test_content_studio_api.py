from fastapi.testclient import TestClient

from app.api import routes
from app.core.config import Settings
from app.main import app


def test_status_exposes_presence_only(monkeypatch):
    for key in ("HINDSIGHT_BASE_URL", "HINDSIGHT_API_KEY", "HINDSIGHT_BANK_ID", "GROQ_API_KEY", "GROQ_MODEL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(routes, "get_settings", lambda: Settings(_env_file=None))

    response = TestClient(app).get("/api/v1/content-studio/status")

    assert response.status_code == 200
    assert response.json() == {"hindsight_configured": False, "groq_configured": False}


def test_brand_retention_is_not_claimed_when_hindsight_is_missing(monkeypatch):
    for key in ("HINDSIGHT_BASE_URL", "HINDSIGHT_API_KEY", "HINDSIGHT_BANK_ID", "GROQ_API_KEY", "GROQ_MODEL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(routes, "get_settings", lambda: Settings(_env_file=None))

    response = TestClient(app).post(
        "/api/v1/content-studio/brand",
        json={
            "brand_id": "sample",
            "brand_name": "Sample",
            "audience": "Readers",
            "tone": "Warm",
            "content_style": "Stories",
            "avoid": "Hype",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Brand information could not be confirmed in Hindsight"
