import re

URGENT = re.compile(r"urgent|asap|today|emergency|deadline|court date", re.I)
HIGH_VALUE = re.compile(r"payment|invoice|contract|settlement|retainer|sign", re.I)

MATTERS = {
    "family": re.compile(r"divorce|custody|child|marriage", re.I),
    "immigration": re.compile(r"visa|immigration|green card|asylum", re.I),
    "property": re.compile(r"property|tenant|landlord|lease|real estate", re.I),
    "employment": re.compile(r"fired|dismissal|wrongful|workplace|harassment", re.I),
}


def classify(text: str) -> dict:
    matter = next((k for k, rx in MATTERS.items() if rx.search(text or "")), "general")
    return {
        "matter": matter,
        "urgent": bool(URGENT.search(text or "")),
        "high_value": bool(HIGH_VALUE.search(text or "")),
    }
