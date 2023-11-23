import re

from .settings import DEFAULTS, Settings


def _any(keywords: list[str], text: str) -> bool:
    return any(re.search(re.escape(k), text, re.I) for k in keywords)


def classify(text: str, settings: Settings | None = None) -> dict:
    """Tag a message with matter / urgency / value.

    Rules come from `settings` when provided (the live, editable config); the
    no-arg form uses built-in defaults so it stays hermetic for tests.
    """
    s = settings or DEFAULTS
    text = text or ""
    matter = next(
        (name for name, kws in s.matters.items() if _any(kws, text)), "general"
    )
    return {
        "matter": matter,
        "urgent": _any(s.urgent_keywords, text),
        "high_value": _any(s.high_value_keywords, text),
    }
