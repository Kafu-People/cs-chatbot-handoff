"""Operator handoff queue, backed by SQLite. When the bot escalates a case it
lands here for a human lawyer/team to claim, annotate and resolve."""
import json
from datetime import datetime, timezone

from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_case(row) -> dict:
    return {
        "id": row["id"],
        "session_id": row["session_id"],
        "lead": json.loads(row["lead"]) if row["lead"] else {},
        "matter": row["matter"],
        "priority": row["priority"],
        "queue": row["queue"],
        "last_message": row["last_message"],
        "status": row["status"],
        "operator": row["operator"],
        "notes": json.loads(row["notes"]) if row["notes"] else [],
        "created_at": row["created_at"],
        "claimed_at": row["claimed_at"],
        "resolved_at": row["resolved_at"],
    }


def add(case: dict) -> dict:
    now = _now()
    with connect() as c:
        n = c.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        case_id = f"case_{n + 1}"
        c.execute(
            """
            INSERT INTO cases (id, session_id, lead, matter, priority, queue,
                               last_message, status, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'waiting', '[]', ?)
            """,
            (
                case_id,
                case.get("session_id"),
                json.dumps(case.get("lead", {})),
                case.get("matter"),
                case.get("priority"),
                case.get("queue"),
                case.get("last_message"),
                now,
            ),
        )
    return get(case_id)


def get(case_id: str) -> dict | None:
    with connect() as c:
        row = c.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    return _row_to_case(row) if row else None


def claim(case_id: str, operator: str) -> dict | None:
    with connect() as c:
        row = c.execute(
            "SELECT status FROM cases WHERE id = ?", (case_id,)
        ).fetchone()
        if not row or row["status"] != "waiting":
            return None
        c.execute(
            "UPDATE cases SET status='claimed', operator=?, claimed_at=? WHERE id=?",
            (operator, _now(), case_id),
        )
    return get(case_id)


def resolve(case_id: str, operator: str | None = None) -> dict | None:
    with connect() as c:
        row = c.execute(
            "SELECT status FROM cases WHERE id = ?", (case_id,)
        ).fetchone()
        if not row or row["status"] == "resolved":
            return None
        c.execute(
            "UPDATE cases SET status='resolved', resolved_at=?, "
            "operator=COALESCE(?, operator) WHERE id=?",
            (_now(), operator, case_id),
        )
    return get(case_id)


def add_note(case_id: str, author: str, text: str) -> dict | None:
    case = get(case_id)
    if not case:
        return None
    notes = case["notes"]
    notes.append({"author": author, "text": text, "at": _now()})
    with connect() as c:
        c.execute(
            "UPDATE cases SET notes=? WHERE id=?", (json.dumps(notes), case_id)
        )
    return get(case_id)


def all_cases() -> list:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM cases ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return [_row_to_case(r) for r in rows]


def stats() -> dict:
    with connect() as c:
        rows = c.execute("SELECT status, priority, matter FROM cases").fetchall()
    total = len(rows)
    by_status: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    by_matter: dict[str, int] = {}
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
        by_priority[r["priority"] or "normal"] = (
            by_priority.get(r["priority"] or "normal", 0) + 1
        )
        by_matter[r["matter"] or "general"] = (
            by_matter.get(r["matter"] or "general", 0) + 1
        )
    return {
        "total": total,
        "by_status": by_status,
        "by_priority": by_priority,
        "by_matter": by_matter,
    }
