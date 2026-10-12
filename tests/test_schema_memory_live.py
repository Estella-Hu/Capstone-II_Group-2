"""Opt-in tests against the configured database; only temporary records are removed."""
import logging
import os
import secrets
from uuid import uuid4

import pytest

if os.getenv("RUN_NEON_TESTS") != "1":
    pytest.skip("Set RUN_NEON_TESTS=1 to test the configured database", allow_module_level=True)

# Upstream logs bearer tokens. Suppress logging during these authenticated tests.
logging.disable(logging.CRITICAL)

from fastapi.testclient import TestClient  # noqa: E402
from backend.app import app  # noqa: E402
from backend.app import ROOT  # noqa: E402
from backend.schema_memory import connect  # noqa: E402
from pneuma_seeker.routers.auth import user_db  # noqa: E402
from dotenv import dotenv_values  # noqa: E402
from pneuma_seeker.shared.config import Config  # noqa: E402
from pneuma_seeker.services.language_model.impl.openai_llm import OpenAILLM  # noqa: E402


def test_backend_uses_local_model_credentials_and_endpoint():
    local = dotenv_values(ROOT / ".env")
    config = Config()
    assert config.OPENAI_API_KEY == local["OPENAI_API_KEY"]
    model = OpenAILLM(config, logging.getLogger(__name__))
    expected = local.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    assert str(model.client.base_url).rstrip("/") == expected.rstrip("/")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as value:
        yield value


@pytest.fixture
def accounts(client):
    ids, headers = [], []
    try:
        for _ in range(2):
            email = f"capstone-test-{uuid4().hex}@example.com"
            password = secrets.token_urlsafe(24)
            response = client.post("/api/auth/register", json={"email": email, "password": password})
            assert response.status_code == 200
            ids.append(response.json()["user_id"])
            response = client.post("/api/auth/login", json={"email": email, "password": password})
            assert response.status_code == 200
            headers.append({"Authorization": "Bearer " + response.json()["access_token"]})
        yield ids, headers
    finally:
        for user_id in ids:
            with connect() as conn:
                conn.execute("DELETE FROM schema_memories WHERE user_id = %s", (user_id,))
                conn.execute("DELETE FROM memory_entries WHERE user_id = %s", (user_id,))
            user_db.delete_user(user_id)


def test_bootstrap_and_existing_memory(client, accounts):
    ids, headers = accounts
    assert client.get("/").json() == {"status": "ok"}
    response = client.post("/api/auth/login", json={
        "email": os.environ["ADMIN_EMAIL"], "password": os.environ["ADMIN_PASSWORD"],
    })
    assert response.status_code == 200
    response = client.post("/api/memory/entries", headers=headers[0], json={
        "memory_type": "user_preference", "content": "Temporary connectivity test; use two decimal places.",
    })
    assert response.status_code == 200
    memory_id = response.json()["memory_id"]
    response = client.get("/api/memory/entries?memory_type=user_preference", headers=headers[0])
    assert any(row["memory_id"] == memory_id for row in response.json()["items"])
    response = client.get("/api/memory/entries?memory_type=user_preference", headers=headers[1])
    assert all(row["memory_id"] != memory_id for row in response.json()["items"])
    assert client.delete(f"/api/memory/entries/{memory_id}", headers=headers[0]).status_code == 200


def test_schema_memory_roundtrip_and_ownership(client, accounts):
    ids, headers = accounts
    payload = {
        "session_id": "temporary-test-session", "domain": "environment",
        "question": "Compare freshwater beach exceedance rates by year.",
        "intent_summary": "Yearly freshwater water-quality comparison.",
        "target_schema": {"annual_rates": {"columns": ["year", "exceedance_rate"]}},
        "script": "result = annual_rates.sort_values('year')",
        "user_definitions": {"rounding": 2}, "run_id": "temporary-connectivity-test",
    }
    assert client.post("/api/schema-memory/entries", json=payload).status_code == 401
    assert client.post("/api/schema-memory/entries", headers=headers[0],
                       json={**payload, "user_id": ids[1]}).status_code == 422
    response = client.post("/api/schema-memory/entries", headers=headers[0], json=payload)
    assert response.status_code == 201
    saved = response.json()
    assert saved["user_id"] == ids[0]
    for key, value in payload.items():
        assert saved[key] == value
    memory_id = saved["memory_id"]
    response = client.get("/api/schema-memory/entries?domain=environment", headers=headers[0])
    assert any(row["memory_id"] == memory_id for row in response.json()["items"])
    assert client.get("/api/schema-memory/entries?domain=legal", headers=headers[0]).json()["items"] == []
    assert client.get("/api/schema-memory/entries", headers=headers[1]).json()["items"] == []
    assert client.delete(f"/api/schema-memory/entries/{memory_id}", headers=headers[1]).status_code == 404
    assert client.get("/api/schema-memory/entries?limit=101", headers=headers[0]).status_code == 422
    assert client.delete(f"/api/schema-memory/entries/{memory_id}", headers=headers[0]).status_code == 204
    assert client.get("/api/schema-memory/entries", headers=headers[0]).json()["items"] == []
