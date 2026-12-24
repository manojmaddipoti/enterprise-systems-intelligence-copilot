import json
import secrets
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from agents.investigate import NAME, investigate
from app.main import app


def test_server_identity(monkeypatch):
    client = TestClient(app)
    token = secrets.token_hex(32)
    monkeypatch.setenv(
        "COPILOT_IDENTITIES", json.dumps({"viewer": {"role": "APP_ANALYST", "token": token}})
    )
    assert client.get("/audit/events").status_code == 401
    client.headers["Authorization"] = "Bearer " + token
    assert client.get("/audit/events?role=APP_ADMIN").status_code == 403
    assert client.post("/drafts/foo/approve?role=APP_MANAGER").status_code == 403
    assert client.get("/evals/results").status_code == 200
    monkeypatch.setenv("COPILOT_IDENTITIES", "{}")
    assert client.get("/drafts").status_code == 503


@pytest.mark.parametrize("provider", ["claude", "openai"])
@pytest.mark.parametrize("change", ["invoice", "name", "duplicate", "none"])
def test_scoped_dispatch(monkeypatch, provider, change):
    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.setenv(key, secrets.token_hex(16))
    args = {"invoice": "INV-10001" if change == "invoice" else "INV-10492"}
    name = "create_draft_action" if change == "name" else NAME
    result = Mock()
    n = 2 if change == "duplicate" else 1
    result.json.return_value = {
        "content": [{"type": "tool_use", "name": name, "input": args}] * n,
        "output": [{"type": "function_call", "name": name, "arguments": json.dumps(args)}] * n,
        "usage": {"input_tokens": 100, "output_tokens": 10},
    }
    monkeypatch.setattr("agents.investigate.httpx.post", Mock(return_value=result))
    if change != "none":
        with pytest.raises(ValueError):
            investigate("INV-10492", provider, "fixture")
    else:
        record = investigate("INV-10492", provider, "fixture", (1, 5))
        assert record["estimated_api_usd"] == pytest.approx(0.00015)
        assert "NO_PO_MATCH" in record["answer"]
