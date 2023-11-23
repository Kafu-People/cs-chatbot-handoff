from .schemas import Lead

# Very small slot-filling intake state machine.
SLOTS = ["name", "phone", "matter_type"]
PROMPTS = {
    "name": "Hello, I'm an attorney with the firm. To get started, what's your full name?",
    "phone": "Thank you. What's the best phone number to reach you?",
    "matter_type": "Got it. Briefly, what's your legal question or the matter you need help with?",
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
