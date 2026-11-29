from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app import main as main_module
from app.main import create_app


def test_health_endpoint_returns_ok() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert isinstance(payload["gemini_configured"], bool)
    assert payload["model"] != "gemini-2.5-flash"
    assert len(payload["model"]) > 0


def test_spa_static_serving_when_dist_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dist_dir = tmp_path / "dist"
    (dist_dir / "assets").mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>SPA OK</body></html>", encoding="utf-8")
    (dist_dir / "assets" / "app.js").write_text("console.log('ok');", encoding="utf-8")

    monkeypatch.setattr(main_module, "FRONTEND_DIST_DIR", dist_dir)
    app = create_app()
    client = TestClient(app)

    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "SPA OK" in root_resp.text

    asset_resp = client.get("/assets/app.js")
    assert asset_resp.status_code == 200
    assert "console.log" in asset_resp.text

    # API routes continue working alongside SPA fallback
    health_resp = client.get("/api/health")
    assert health_resp.status_code == 200
