# Session store backed by SQLite (see app/db.py).
import json
from datetime import datetime, timezone

from .db import connect
from .schemas import Lead


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get(session_id: str) -> dict:
    """Return the session state, creating an empty one if it doesn't exist."""
    with connect() as c:
        row = c.execute(
            "SELECT lead, transcript, handed_off, category FROM sessions WHERE session_id = ?",
            (session_id,),
        ).fetchone()
    if row is None:
        return {"lead": Lead(), "transcript": [], "handed_off": False, "category": None}
    return {
        "lead": Lead(**json.loads(row["lead"])),
        "transcript": json.loads(row["transcript"]),
        "handed_off": bool(row["handed_off"]),
        "category": row["category"],
    }


def save(session_id: str, state: dict) -> None:
    lead = state["lead"]
    lead_json = json.dumps(lead.model_dump())
    transcript_json = json.dumps(state.get("transcript", []))
    handed_off = 1 if state.get("handed_off") else 0
    category = state.get("category")
    now = _now()
    with connect() as c:
        c.execute(
            """
            INSERT INTO sessions (session_id, lead, transcript, handed_off, category, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                lead = excluded.lead,
                transcript = excluded.transcript,
                handed_off = excluded.handed_off,
                category = excluded.category,
                updated_at = excluded.updated_at
            """,
            (session_id, lead_json, transcript_json, handed_off, category, now, now),
        )


def transcript(session_id: str) -> list:
    """Full conversation transcript for a session."""
    return get(session_id)["transcript"]


def count() -> int:
    with connect() as c:
        return c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]


def _summary(row) -> dict:
    lead = json.loads(row["lead"]) if row["lead"] else {}
    turns = json.loads(row["transcript"]) if row["transcript"] else []
    last = turns[-1]["text"] if turns else ""
    return {
        "session_id": row["session_id"],
        "category": row["category"] or "general",
        "name": lead.get("name") or "Anonymous",
        "phone": lead.get("phone"),
        "handed_off": bool(row["handed_off"]),
        "messages": len(turns),
        "last_message": last,
        "updated_at": row["updated_at"],
    }


def list_conversations(category: str | None = None) -> list:
    """Saved chat histories, newest first, optionally filtered by category."""
    sql = "SELECT * FROM sessions"
    params: tuple = ()
    if category:
        sql += " WHERE COALESCE(category, 'general') = ?"
        params = (category,)
    sql += " ORDER BY updated_at DESC"
    with connect() as c:
        rows = c.execute(sql, params).fetchall()
    return [_summary(r) for r in rows]


def delete(session_id: str) -> bool:
    """Delete a saved conversation. Returns True if a row was removed."""
    with connect() as c:
        cur = c.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        return cur.rowcount > 0


def category_counts() -> dict:
    """How many saved conversations fall under each category."""
    with connect() as c:
        rows = c.execute(
            "SELECT COALESCE(category, 'general') AS cat, COUNT(*) AS n "
            "FROM sessions GROUP BY cat ORDER BY n DESC"
        ).fetchall()
    return {r["cat"]: r["n"] for r in rows}
