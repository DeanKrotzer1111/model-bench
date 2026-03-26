from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api.main import app


@pytest.fixture
def client():
    """Synchronous test client (does not require a real database)."""
    return TestClient(app, raise_server_exceptions=False)


class TestHealthEndpoints:
    def test_health(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}

    def test_ready(self, client):
        resp = client.get("/ready")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ready"}


class TestScorersEndpoint:
    def test_list_scorers(self, client):
        resp = client.get("/api/evals/scorers")
        assert resp.status_code == 200
        data = resp.json()
        assert "exact_match" in data
        assert "bleu" in data
        assert "rouge" in data
        assert "llm_judge" in data
        assert "semantic_similarity" in data
