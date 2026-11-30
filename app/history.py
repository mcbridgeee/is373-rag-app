"""Each therapist's past questions, so the Ask page can reopen an answer.

A saved answer keeps the passages it was built from, so reopening it shows the
same evidence even after a transcript is re-uploaded. Only the therapist who
asked can see their own history.
"""

import json
import time

from app.database import connect
from app.rag.answer import Answer
from app.rag.corpus import Chunk
from app.rag.store import Hit

SCHEMA = """
CREATE TABLE IF NOT EXISTS ask_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
    client_id TEXT NOT NULL,
    asked_at INTEGER NOT NULL,
    question TEXT NOT NULL,
    method TEXT NOT NULL,
    result TEXT NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ask_history_user ON ask_history(username, id);
"""
LIMIT = 20


def _dump(result: Answer) -> str:
    return json.dumps(
        {
            "text": result.text,
            "cited": result.cited,
            "warnings": result.warnings,
            "generated": result.generated,
            "hits": [
                {"chunk": vars(hit.chunk), "score": hit.score, "method": hit.method}
                for hit in result.hits
            ],
        }
    )


def _load(raw: str) -> Answer:
    data = json.loads(raw)
    hits = [Hit(Chunk(**h["chunk"]), h["score"], h["method"]) for h in data["hits"]]
    return Answer(
        text=data["text"],
        hits=hits,
        cited=data["cited"],
        warnings=data["warnings"],
        generated=data["generated"],
    )


def save(settings, username, client_id, question, method, result: Answer) -> int:
    """Save an answer. Asking the same question again replaces the older copy."""
    with connect(settings) as connection:
        older = connection.execute(
            "SELECT MAX(pinned) FROM ask_history WHERE username = ? AND client_id = ?"
            " AND question = ? AND method = ?",
            (username, client_id, question, method),
        ).fetchone()[0]
        connection.execute(
            "DELETE FROM ask_history WHERE username = ? AND client_id = ?"
            " AND question = ? AND method = ?",
            (username, client_id, question, method),
        )
        cursor = connection.execute(
            "INSERT INTO ask_history (username, client_id, asked_at, question, method, result)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (username, client_id, int(time.time()), question, method, _dump(result)),
        )
        if older:
            connection.execute(
                "UPDATE ask_history SET pinned = 1 WHERE id = ?", (cursor.lastrowid,)
            )
        return cursor.lastrowid


def recent(settings, username, client_id) -> list[dict]:
    with connect(settings) as connection:
        rows = connection.execute(
            "SELECT id, question, asked_at, pinned FROM ask_history"
            " WHERE username = ? AND client_id = ? ORDER BY pinned DESC, id DESC LIMIT ?",
            (username, client_id, LIMIT),
        ).fetchall()
    return [dict(row) for row in rows]


def get(settings, username, client_id, ask_id) -> dict | None:
    """One saved answer, only if this therapist asked it."""
    with connect(settings) as connection:
        row = connection.execute(
            "SELECT * FROM ask_history WHERE id = ? AND username = ? AND client_id = ?",
            (ask_id, username, client_id),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "question": row["question"],
        "method": row["method"],
        "result": _load(row["result"]),
    }


def set_pinned(settings, username, client_id, ask_id, pinned: bool) -> bool:
    with connect(settings) as connection:
        cursor = connection.execute(
            "UPDATE ask_history SET pinned = ? WHERE id = ? AND username = ? AND client_id = ?",
            (int(pinned), ask_id, username, client_id),
        )
    return cursor.rowcount == 1


def delete(settings, username, client_id, ask_id) -> bool:
    with connect(settings) as connection:
        cursor = connection.execute(
            "DELETE FROM ask_history WHERE id = ? AND username = ? AND client_id = ?",
            (ask_id, username, client_id),
        )
    return cursor.rowcount == 1
