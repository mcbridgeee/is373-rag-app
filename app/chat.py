"""Chats: each therapist's conversations about one client, kept so they can be reopened.

A chat belongs to one therapist and one client. Each message is stored with
what it showed (an answer keeps the passages it was built from), so reopening a
chat shows the same evidence even after a transcript is re-uploaded. Nobody
else can open another therapist's chats.
"""

import json
import time

from app.database import connect
from app.history import _dump, _load

SCHEMA = """
CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
    client_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0 CHECK(pinned IN (0, 1))
);
CREATE INDEX IF NOT EXISTS chats_user ON chats(username, client_id, updated_at);
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    data TEXT NOT NULL DEFAULT '{}',
    at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS chat_messages_chat ON chat_messages(chat_id, id);
"""
TITLE_LENGTH = 48
LIMIT = 30


def upgrade(connection) -> None:
    """Databases made before chats could be pinned get the column here."""
    columns = {row[1] for row in connection.execute("PRAGMA table_info(chats)")}
    if "pinned" not in columns:
        connection.execute(
            "ALTER TABLE chats ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0"
        )


def _title(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= TITLE_LENGTH:
        return text
    return text[: TITLE_LENGTH - 1].rsplit(" ", 1)[0] + "…"


def start(settings, username, client_id, first_message: str) -> int:
    now = int(time.time())
    with connect(settings) as connection:
        cursor = connection.execute(
            "INSERT INTO chats (username, client_id, title, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (username, client_id, _title(first_message), now, now),
        )
        return cursor.lastrowid


def owns(settings, username, client_id, chat_id) -> bool:
    with connect(settings) as connection:
        row = connection.execute(
            "SELECT 1 FROM chats WHERE id = ? AND username = ? AND client_id = ?",
            (chat_id, username, client_id),
        ).fetchone()
    return row is not None


def add(settings, chat_id, role, kind, text, data=None, answer=None) -> int:
    """Store one message. ``answer`` is an Answer, saved with its passages."""
    payload = dict(data or {})
    if answer is not None:
        payload["answer"] = json.loads(_dump(answer))
    now = int(time.time())
    with connect(settings) as connection:
        cursor = connection.execute(
            "INSERT INTO chat_messages (chat_id, role, kind, text, data, at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (chat_id, role, kind, text, json.dumps(payload), now),
        )
        connection.execute(
            "UPDATE chats SET updated_at = ? WHERE id = ?", (now, chat_id)
        )
        return cursor.lastrowid


def messages(settings, chat_id) -> list[dict]:
    with connect(settings) as connection:
        rows = connection.execute(
            "SELECT id, role, kind, text, data FROM chat_messages WHERE chat_id = ? ORDER BY id",
            (chat_id,),
        ).fetchall()
    found = []
    for row in rows:
        data = json.loads(row["data"])
        if "answer" in data:
            data["answer"] = _load(json.dumps(data["answer"]))
        found.append({**dict(row), "data": data})
    return found


def get(settings, username, client_id, chat_id) -> dict | None:
    with connect(settings) as connection:
        row = connection.execute(
            "SELECT id, title, pinned FROM chats WHERE id = ? AND username = ? AND client_id = ?",
            (chat_id, username, client_id),
        ).fetchone()
    return dict(row) if row else None


def recent(settings, username, client_id) -> list[dict]:
    with connect(settings) as connection:
        rows = connection.execute(
            "SELECT id, title, updated_at, pinned FROM chats WHERE username = ? AND client_id = ?"
            " ORDER BY pinned DESC, updated_at DESC, id DESC LIMIT ?",
            (username, client_id, LIMIT),
        ).fetchall()
    return [dict(row) for row in rows]


def set_pinned(settings, username, client_id, chat_id, pinned: bool) -> bool:
    with connect(settings) as connection:
        cursor = connection.execute(
            "UPDATE chats SET pinned = ? WHERE id = ? AND username = ? AND client_id = ?",
            (int(pinned), chat_id, username, client_id),
        )
    return cursor.rowcount == 1


def delete(settings, username, client_id, chat_id) -> bool:
    with connect(settings) as connection:
        cursor = connection.execute(
            "DELETE FROM chats WHERE id = ? AND username = ? AND client_id = ?",
            (chat_id, username, client_id),
        )
    return cursor.rowcount == 1
