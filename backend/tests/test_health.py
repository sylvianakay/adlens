from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_health():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_settings_read_env():
    assert settings.eur_usd_rate > 0
    assert settings.data_path.joinpath("google_ads_campaigns.json").exists()
