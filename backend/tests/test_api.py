from __future__ import annotations

import httpx
import pytest
from asgi_lifespan import LifespanManager

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        app_env="test",
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'sanskrita-test.db'}",
        translator_backend="demo",
        auto_create_schema=True,
        enable_wsd=True,
        enable_grammar_validation=True,
        enable_sandhi_correction=True,
        enable_fuzzy_confidence=True,
    )


@pytest.mark.asyncio
async def test_translate_persists_and_returns_analysis(settings: Settings) -> None:
    app = create_app(settings)
    async with LifespanManager(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post("/api/v1/translate", json={"text": "The bat flies at night."})
        assert response.status_code == 200
        payload = response.json()
        assert payload["provider"] == "demo"
        assert payload["senses"][0]["selectedSense"] == "flying mammal"
        assert payload["grammar"]["score"] < 1
        assert "Demo translator is active" in payload["warnings"][0]

        history = await client.get("/api/v1/translations")
        assert history.status_code == 200
        assert history.json()[0]["id"] == payload["id"]


@pytest.mark.asyncio
async def test_evaluate_and_rules_endpoints(settings: Settings) -> None:
    app = create_app(settings)
    async with LifespanManager(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        eval_resp = await client.post(
            "/api/v1/evaluate",
            json={"candidate": "ज्ञानं बलम् अस्ति।", "reference": "ज्ञानं बलम् अस्ति।"},
        )
        assert eval_resp.status_code == 200
        data = eval_resp.json()
        assert data["exactMatch"] is True
        assert data["bleuScore"] > 90.0

        rules_resp = await client.get("/api/v1/rules")
        assert rules_resp.status_code == 200
        rules = rules_resp.json()["rules"]
        assert len(rules) >= 4
        assert rules[0]["id"] == "AST-6.1.101"


@pytest.mark.asyncio
async def test_validation_and_readiness(settings: Settings) -> None:
    app = create_app(settings)
    async with LifespanManager(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        invalid = await client.post("/api/v1/translate", json={"text": "  "})
        assert invalid.status_code == 422
        ready = await client.get("/api/v1/health/ready")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ready"
