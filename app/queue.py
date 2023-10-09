"""Operator handoff queue. When the bot escalates a case it lands here for a
human lawyer/team to claim and resolve."""
from datetime import datetime

_cases = []


def add(case: dict) -> dict:
    rec = {
        "id": f"case_{len(_cases) + 1}",
        "status": "waiting",
        "operator": None,
        "created_at": datetime.utcnow().isoformat(),
        **case,
    }
    _cases.append(rec)
    return rec


def claim(case_id: str, operator: str) -> dict | None:
    c = next((x for x in _cases if x["id"] == case_id), None)
    if c and c["status"] == "waiting":
        c["status"] = "claimed"
        c["operator"] = operator
        c["claimed_at"] = datetime.utcnow().isoformat()
    return c


def all_cases():
    return list(reversed(_cases))
