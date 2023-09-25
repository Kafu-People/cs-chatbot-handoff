from .schemas import Lead

# Very small slot-filling intake state machine.
SLOTS = ["name", "phone", "matter_type"]
PROMPTS = {
    "name": "Hi! I can help get your case started. What's your full name?",
    "phone": "Thanks. What's the best phone number to reach you?",
    "matter_type": "Got it. Briefly, what is your matter about?",
}


def next_slot(lead: Lead):
    for slot in SLOTS:
        if not getattr(lead, slot):
            return slot
    return None


def fill(lead: Lead, slot: str, value: str) -> Lead:
    data = lead.model_dump()
    data[slot] = value.strip()
    return Lead(**data)
