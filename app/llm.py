import logging
import os

from .settings import DEFAULTS, Settings

log = logging.getLogger("chatbot.llm")

_ENV_KEY = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}


def _openai_reply(s: Settings, api_key: str, prompt: str) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    resp = client.chat.completions.create(
        model=s.llm_model,
        messages=[{"role": "system", "content": s.llm_system_prompt},
                  {"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return (resp.choices[0].message.content or "").strip()


def _anthropic_reply(s: Settings, api_key: str, prompt: str) -> str:
    from anthropic import Anthropic
    client = Anthropic(api_key=api_key)
    resp = client.messages.create(
        model=s.llm_model,
        max_tokens=1024,
        system=s.llm_system_prompt,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip()


_PROVIDERS = {"openai": _openai_reply, "anthropic": _anthropic_reply}


# Generate a chat reply with the configured provider ("key type"). The API key,
# model, provider and system prompt come from the editable settings (the key
# falls back to the provider's env var). When no key is configured, or the call
# fails, we return the editable fallback reply and log the reason so a
# misconfiguration (bad key, no quota, wrong model) is diagnosable rather than
# silently looking like "mock data".
def generate(prompt: str, fallback: str, settings: Settings | None = None) -> str:
    s = settings or DEFAULTS
    provider = (s.llm_provider or "openai").lower()
    api_key = (s.llm_api_key or "").strip() or os.getenv(_ENV_KEY.get(provider, ""))
    if not api_key:
        return fallback
    fn = _PROVIDERS.get(provider)
    if not fn:
        log.warning("unknown llm_provider %r; using fallback reply", provider)
        return fallback
    try:
        return fn(s, api_key, prompt) or fallback
    except Exception as e:
        log.warning("LLM call failed (provider=%s, %s: %s); using fallback reply",
                    provider, type(e).__name__, str(e)[:200])
        return fallback
