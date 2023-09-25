# In-memory session store (swap for Redis in production).
from .schemas import Lead

_SESSIONS = {}


def get(session_id: str):
    return _SESSIONS.setdefault(session_id, {"lead": Lead(), "transcript": []})


def save(session_id: str, state):
    _SESSIONS[session_id] = state
