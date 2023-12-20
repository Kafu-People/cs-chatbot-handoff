"""End-to-end tests for the chat -> handoff -> operator flow and the new
settings / case-detail / stats endpoints. Uses an isolated temp DB."""
import os
import tempfile

import pytest

# Point the persistence layer at a throwaway DB before importing the app.
os.environ["CHATBOT_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app import db  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    db.reset_for_tests()
    yield


def _intake(session, name="Jane Doe", phone="555-1234", matter="my visa renewal"):
    for msg in (name, phone, matter):
        client.post("/chat", json={"session_id": session, "message": msg})


def test_intake_then_handoff_creates_case():
    s = "sess-handoff"
    # The handoff fires the moment intake completes; an urgent matter -> high.
    r = None
    for msg in ("Jane Doe", "555-1234", "urgent visa issue, court date tomorrow"):
        r = client.post("/chat", json={"session_id": s, "message": msg})
    assert r.json()["handoff"] is True

    cases = client.get("/queue").json()
    assert len(cases) == 1
    assert cases[0]["lead"]["name"] == "Jane Doe"
    assert cases[0]["priority"] == "high"


def test_case_detail_has_transcript_and_resolves():
    s = "sess-detail"
    _intake(s)
    client.post("/chat", json={"session_id": s, "message": "urgent please"})
    case_id = client.get("/queue").json()[0]["id"]

    detail = client.get(f"/queue/{case_id}").json()
    assert any(t["role"] == "user" for t in detail["transcript"])

    client.post(f"/queue/{case_id}/notes", json={"text": "called back", "author": "op"})
    resolved = client.post(f"/queue/{case_id}/resolve", json={"operator": "op"}).json()
    assert resolved["ok"] is True
    assert resolved["case"]["status"] == "resolved"
    assert resolved["case"]["notes"][0]["text"] == "called back"


def test_settings_roundtrip_changes_classification():
    # Add a custom urgent keyword and confirm it is persisted.
    client.put("/settings", json={"urgent_keywords": ["mayday"]})
    got = client.get("/settings").json()
    assert "mayday" in got["urgent_keywords"]

    s = "sess-custom"
    _intake(s)
    r = client.post("/chat", json={"session_id": s, "message": "mayday help"})
    assert r.json()["handoff"] is True


def test_api_key_is_masked_but_persisted():
    client.put("/settings", json={"llm_api_key": "sk-secret-abcd"})
    got = client.get("/settings").json()
    # The raw key must never come back over the API...
    assert "llm_api_key" not in got
    assert got["llm_api_key_set"] is True
    assert got["llm_api_key_hint"].endswith("abcd")
    # ...but it is stored, so the LLM path would be selected.
    from app.settings import get_settings
    assert get_settings().llm_api_key == "sk-secret-abcd"


def test_llm_used_only_when_key_set(monkeypatch):
    calls = {"n": 0}

    def fake_generate(prompt, fallback, settings=None):
        if not ((settings and settings.llm_api_key) or os.getenv("OPENAI_API_KEY")):
            return fallback
        calls["n"] += 1
        return "LLM ANSWER"

    monkeypatch.setattr("app.main.generate", fake_generate)

    # No key -> fallback (a non-handoff FAQ turn).
    s = "sess-nokey"
    _intake(s, matter="just a general question")
    r = client.post("/chat", json={"session_id": s, "message": "what are your hours?"})
    assert calls["n"] == 0

    # Key set -> LLM is invoked.
    client.put("/settings", json={"llm_api_key": "sk-test"})
    s2 = "sess-key"
    _intake(s2, matter="just a general question")
    r = client.post("/chat", json={"session_id": s2, "message": "what are your hours?"})
    assert r.json()["reply"] == "LLM ANSWER"
    assert calls["n"] >= 1


def test_settings_expose_provider_and_models():
    s = client.get("/settings").json()
    assert s["llm_provider"] == "openai"  # default
    assert "anthropic" in s["provider_models"]
    assert "claude-opus-4-8" in s["provider_models"]["anthropic"]


def test_provider_switch_persists_and_fallback_editable():
    client.put("/settings", json={
        "llm_provider": "anthropic",
        "llm_model": "claude-opus-4-8",
        "fallback_reply": "Our team will call you back.",
    })
    s = client.get("/settings").json()
    assert s["llm_provider"] == "anthropic"
    assert s["llm_model"] == "claude-opus-4-8"
    assert s["fallback_reply"] == "Our team will call you back."


def test_anthropic_provider_selected(monkeypatch):
    # Configure the Anthropic provider + key, and stub the SDK call so no
    # network is hit — assert the anthropic branch (not openai) runs.
    from app import llm
    called = {}

    def fake_anthropic(s, api_key, prompt):
        called["provider"] = "anthropic"
        called["model"] = s.llm_model
        return "CLAUDE SAYS HI"

    def boom_openai(*a, **k):
        raise AssertionError("openai branch must not run for anthropic provider")

    monkeypatch.setitem(llm._PROVIDERS, "anthropic", fake_anthropic)
    monkeypatch.setitem(llm._PROVIDERS, "openai", boom_openai)

    from app.settings import Settings
    s = Settings(llm_provider="anthropic", llm_model="claude-opus-4-8", llm_api_key="sk-ant-test")
    out = llm.generate("hello", fallback="FB", settings=s)
    assert out == "CLAUDE SAYS HI"
    assert called == {"provider": "anthropic", "model": "claude-opus-4-8"}


def test_conversations_saved_and_categorized():
    # Two conversations in different categories.
    _intake("conv-imm", matter="question about my visa")
    _intake("conv-fam", matter="i need help with a divorce")

    counts = client.get("/categories").json()
    assert counts.get("immigration", 0) >= 1
    assert counts.get("family", 0) >= 1

    # Listing + category filter.
    all_convos = client.get("/conversations").json()
    assert {c["session_id"] for c in all_convos} >= {"conv-imm", "conv-fam"}
    imm = client.get("/conversations", params={"category": "immigration"}).json()
    assert all(c["category"] == "immigration" for c in imm)
    assert any(c["session_id"] == "conv-imm" for c in imm)

    # Detail returns the full transcript.
    detail = client.get("/conversations/conv-imm").json()
    assert detail["category"] == "immigration"
    assert any(t["role"] == "user" for t in detail["transcript"])
    assert client.get("/conversations/nope").status_code == 404


def test_delete_conversation():
    _intake("conv-del", matter="question about my visa")
    assert any(c["session_id"] == "conv-del" for c in client.get("/conversations").json())

    assert client.delete("/conversations/conv-del").json()["ok"] is True
    # Gone from the list and detail; deleting again 404s.
    assert all(c["session_id"] != "conv-del" for c in client.get("/conversations").json())
    assert client.get("/conversations/conv-del").status_code == 404
    assert client.delete("/conversations/conv-del").status_code == 404


def test_stats_shape():
    s = "sess-stats"
    _intake(s)
    client.post("/chat", json={"session_id": s, "message": "urgent"})
    stats = client.get("/stats").json()
    assert stats["total"] == 1
    assert stats["sessions"] >= 1
    assert "by_status" in stats
