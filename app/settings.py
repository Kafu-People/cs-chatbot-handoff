"""Runtime-editable configuration for the intake bot.

The handoff/classification rules used to be hardcoded in the source; they now
live here with persisted overrides so the admin/settings page can change them
without a redeploy. Defaults match the original behaviour.
"""
import json

from pydantic import BaseModel, Field

from .db import connect

_KEY = "app"


class Settings(BaseModel):
    urgent_keywords: list[str] = Field(
        default_factory=lambda: [
            "urgent", "asap", "today", "emergency", "deadline", "court date",
        ]
    )
    high_value_keywords: list[str] = Field(
        default_factory=lambda: [
            "payment", "invoice", "contract", "settlement", "retainer", "sign",
        ]
    )
    matters: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "family": ["divorce", "custody", "child", "marriage"],
            "immigration": ["visa", "immigration", "green card", "asylum"],
            "property": ["property", "tenant", "landlord", "lease", "real estate"],
            "employment": ["fired", "dismissal", "wrongful", "workplace", "harassment"],
        }
    )
    handoff_queue: str = "legal-operators"
    # Off by default so the assistant answers the question as a lawyer instead
    # of immediately escalating once a phone number is on file. Truly urgent /
    # high-value matters still hand off (see classifier/handoff).
    escalate_on_phone: bool = False
    # "key type" — which AI provider the API key belongs to.
    llm_provider: str = "openai"  # "openai" | "anthropic"
    llm_model: str = "gpt-3.5-turbo"
    llm_system_prompt: str = (
        "You are an experienced attorney at a law firm, speaking directly with a "
        "prospective client. Answer every question the way a lawyer would: state the "
        "relevant legal principles, lay out the options, flag the risks and deadlines, "
        "and give concrete next steps — in clear, plain language. Be specific to the "
        "facts the client gives, and ask a clarifying question when you need more. If a "
        "matter needs formal representation, a filing, or in-person review, say so and "
        "offer to connect them with the firm. Always include a brief note that this is "
        "general legal information, not formal legal advice, and does not create an "
        "attorney-client relationship."
    )
    # When set, the chat uses the LLM instead of the fallback reply.
    # Never returned in plaintext by the API (see public_view()).
    llm_api_key: str = ""
    # Shown when the LLM is unavailable (no key, or an API error). Editable so
    # it isn't a hardcoded "mock" message.
    fallback_reply: str = "Thanks — I've noted that and a member of our team will follow up with you shortly."


# Suggested models per provider (used by the settings page; not enforced).
PROVIDER_MODELS = {
    "openai": ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"],
    "anthropic": ["claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5"],
}
PROVIDER_DEFAULT_MODEL = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-opus-4-8",
}


class SettingsPatch(BaseModel):
    """All fields optional; only provided ones are updated."""
    urgent_keywords: list[str] | None = None
    high_value_keywords: list[str] | None = None
    matters: dict[str, list[str]] | None = None
    handoff_queue: str | None = None
    escalate_on_phone: bool | None = None
    llm_provider: str | None = None
    llm_model: str | None = None
    llm_system_prompt: str | None = None
    llm_api_key: str | None = None
    fallback_reply: str | None = None


DEFAULTS = Settings()


def public_view(s: Settings) -> dict:
    """Settings safe to send to the browser: the API key is masked so it is
    never exposed, only its presence and last 4 chars."""
    data = s.model_dump()
    key = (data.pop("llm_api_key", "") or "").strip()
    data["llm_api_key_set"] = bool(key)
    data["llm_api_key_hint"] = ("…" + key[-4:]) if len(key) >= 4 else ("set" if key else "")
    data["provider_models"] = PROVIDER_MODELS
    return data


def get_settings() -> Settings:
    """Current settings: persisted overrides merged onto defaults.

    Resilient to a missing/locked DB so the classifier still works offline.
    """
    try:
        with connect() as c:
            row = c.execute(
                "SELECT value FROM settings WHERE key = ?", (_KEY,)
            ).fetchone()
    except Exception:
        return DEFAULTS
    if not row:
        return DEFAULTS
    data = DEFAULTS.model_dump()
    data.update(json.loads(row["value"]))
    return Settings(**data)


def update_settings(patch: SettingsPatch) -> Settings:
    current = get_settings().model_dump()
    changes = patch.model_dump(exclude_none=True)
    current.update(changes)
    merged = Settings(**current)  # re-validates
    with connect() as c:
        c.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (_KEY, json.dumps(merged.model_dump())),
        )
    return merged
