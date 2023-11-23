# Decide whether a conversation must be handed to a human operator.
from .settings import DEFAULTS, Settings


def needs_handoff(signals: dict, collected, settings: Settings | None = None) -> bool:
    s = settings or DEFAULTS
    if signals.get("urgent") or signals.get("high_value"):
        return True
    # if we have enough info and it's a real matter, escalate to book a consult
    if s.escalate_on_phone and collected.phone and signals.get("matter") != "general":
        return True
    return False


def handoff_payload(collected, signals, settings: Settings | None = None) -> dict:
    s = settings or DEFAULTS
    return {
        "queue": s.handoff_queue,
        "priority": "high" if signals.get("urgent") else "normal",
        "lead": collected.model_dump(),
        "matter": signals.get("matter"),
    }
