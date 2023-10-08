# Decide whether a conversation must be handed to a human operator.
HANDOFF_QUEUE = "legal-operators"


def needs_handoff(signals: dict, collected) -> bool:
    if signals.get("urgent") or signals.get("high_value"):
        return True
    # if we have enough info and it's a real matter, escalate to book a consult
    if collected.phone and signals.get("matter") != "general":
        return True
    return False


def handoff_payload(collected, signals):
    return {
        "queue": HANDOFF_QUEUE,
        "priority": "high" if signals.get("urgent") else "normal",
        "lead": collected.model_dump(),
        "matter": signals.get("matter"),
    }
