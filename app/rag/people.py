"""Who a client talks about, learned from each transcript when it is imported.

Search embeds passages as written, and the transcripts say "Ashley", not "my
sister", so a question about her sister misses them. When a transcript is
added, the model lists the people in it and how they relate to the client.
Search then adds the name when a question uses the role. The list is saved
per session and redone only when that session's text changes.
"""

import json
import os
import re

import httpx

from app.rag.answer import GROQ_URL, model_name

PROMPT = """List the people the client mentions in this therapy session transcript.
Return JSON only: {"people": [{"name": "...", "role": "..."}]}
- name: exactly as written in the transcript, e.g. "Ashley" or "Dr. Patel".
- role: ONE lowercase word for who they are to the client, e.g. sister, mother,
  boss, coworker, partner, friend, doctor, psychiatrist.
- Leave out the client and the therapist. Leave out anyone whose role is not stated.
- Return {"people": []} if there is no one."""

ROLE = re.compile(r"^[a-z]{2,20}$")
MAX_PEOPLE = 20


def _call_groq(body: str, key: str) -> str:
    request = {
        "model": model_name(),
        "temperature": 0,
        "max_completion_tokens": 400,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": body},
        ],
    }
    headers = {"Authorization": f"Bearer {key}"}
    with httpx.Client(timeout=httpx.Timeout(15.0, connect=5.0)) as client:
        response = client.post(GROQ_URL, json=request, headers=headers)
        if response.status_code == 400:  # a model without JSON mode: ask plainly
            request.pop("response_format", None)
            response = client.post(GROQ_URL, json=request, headers=headers)
        response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def clean(raw: str, body: str) -> list[dict]:
    """Keep only well-formed people whose name really appears in the transcript."""
    match = re.search(r"\{.*\}", raw or "", re.S)  # tolerate text around the JSON
    try:
        people = json.loads(match.group(0) if match else raw).get("people", [])
    except (ValueError, AttributeError):
        return []
    kept = {}
    for person in people if isinstance(people, list) else []:
        if not isinstance(person, dict):
            continue
        name = str(person.get("name", "")).strip()
        role = str(person.get("role", "")).strip().lower()
        if 1 < len(name) <= 40 and ROLE.match(role) and name in body:
            kept[name] = role
    return [{"name": n, "role": r} for n, r in list(kept.items())[:MAX_PEOPLE]]


def fill(index, extract=None) -> int:
    """Learn the people in every session that has no list for its current text.

    ``extract(body) -> raw JSON text`` is the model call; tests pass their own.
    With no key and no extractor, nothing runs and sessions stay pending.
    Returns how many sessions were done.
    """
    key = os.environ.get("GROQ_API_KEY", "")
    if extract is None:
        if not key:
            return 0
        extract = lambda body: _call_groq(body, key)  # noqa: E731
    done = 0
    for session_id, content_hash, body in index.sessions_without_people():
        try:
            raw = extract(body)
        except (httpx.HTTPError, KeyError, IndexError):
            continue  # try again next start or upload
        index.save_people(session_id, content_hash, clean(raw, body))
        done += 1
    return done


def expand(question: str, people: list[dict]) -> str:
    """The question plus the names behind any roles it mentions, for search only."""
    extra = []
    for person in people:
        role, name = person["role"], person["name"]
        if re.search(rf"\b{re.escape(role)}s?\b", question, re.IGNORECASE) and (
            name.lower() not in question.lower() and name not in extra
        ):
            extra.append(name)
    return " ".join([question, *extra])
