"""The chat: the first screen after login. One message box asks, imports and lists people.

Every page and form here works without JavaScript; chat.js only makes it feel
like a chat (no page reloads, a source panel, a typing indicator).
"""

import re
from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

from app import care, chat, security
from app.features.accounts import _page
from app.features.ask import (
    MAX_QUESTION,
    TOP_K,
    _read_upload,
    _refusal,
    uploads_dir,
)
from app.private_files import private_file
from app.rag import answer as answering, people
from app.rag.corpus import parse

router = APIRouter()
FormText = Annotated[str, Form()]
PASSAGE_ID = re.compile(r"S\d{2}-[CF]\d{3}")
SUGGESTIONS = (
    "Has she mentioned trouble sleeping?",
    "How has her relationship with her sister changed?",
    "What medication is she on?",
    "Who has she talked about?",
)
# "Who has she talked about?" and similar get the people list, not a search.
PEOPLE_QUESTION = re.compile(
    r"\bwho (has|does|did) (she|he|they|the client) (talk|mention|bring up|talked|mentioned)"
    r"|\bwho('s| is) in (her|his|their) life"
    r"|\b(list|show)( me)? (the )?people\b"
    r"|^people\??$",
    re.IGNORECASE,
)
# A short question, or one that points back ("it", "that", "what about"),
# is read together with the previous question so retrieval knows what it means.
FOLLOW_UP = re.compile(
    r"\b(it|that|this|those|these|they|them|then|there|same|anything|else|similar|close|closer)\b"
    r"|^(and|but|what about|how about|why|so)\b",
    re.IGNORECASE,
)
EARLIER_TURNS = 2
CLOSEST = 3


class ChatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=2, max_length=MAX_QUESTION)
    chat_id: int | None = None
    client_id: str | None = None


def _initials(name: str) -> str:
    return "".join(part[0] for part in name.split()[:2]).upper()


def _summary(request, client: dict) -> dict:
    """A client with what the list shows: initials, sessions, last seen, age.

    The demo's transcripts all belong to its one client, so the index's
    sessions are that client's sessions.
    """
    placeholder = bool(client.get("placeholder"))
    sessions = [] if placeholder else request.app.state.rag.sessions()
    for session in sessions:
        session["note"] = care.SESSION_NOTES.get(session["id"], "")
    born = date.fromisoformat(client["dob"])
    today = date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return {
        **client,
        "initials": _initials(client["name"]),
        "tone": care.CLIENTS.index(client) % 5 if client in care.CLIENTS else 0,
        "placeholder": placeholder,
        "sessions": sessions,
        "last_seen": sessions[-1]["session_date"] if sessions else None,
        "age": age,
    }


def _clients(request, query: str = "") -> list[dict]:
    """Every client, most recently seen first, narrowed by a name search."""
    found = [_summary(request, c) for c in care.CLIENTS]
    if query:
        found = [c for c in found if query.lower() in c["name"].lower()]
    found.sort(key=lambda c: c["name"])
    return sorted(found, key=lambda c: c["last_seen"] or "", reverse=True)


def _client_or_404(client_id: str | None) -> dict:
    client = care.find_client(client_id or "")
    if client is None:
        raise HTTPException(404, "No such client.")
    return client


def _page_context(request, user, client=None, query="") -> dict:
    settings = request.app.state.settings
    context = {
        "user": user,
        "clients": _clients(request, query),
        "client_total": len(care.CLIENTS),
        "query": query,
        "client": None,
        "chats": [],
        "people": [],
        "suggestions": SUGGESTIONS,
    }
    if client is not None:
        context.update(
            client=_summary(request, client),
            chats=chat.recent(settings, user["username"], client["id"]),
            people=[] if client.get("placeholder") else request.app.state.rag.people(),
        )
    return context


def _picker(request, user, query="", status=200, **extra):
    """No client open yet: the chat asks who the conversation is about."""
    context = _page_context(request, user, None, query)
    context.update(chat_id=None, messages=[], title="Pick a client", **extra)
    return _page(request, "chat.html", status, **context)


def _chat_page(request, user, client, chat_id=None, status=200, **extra):
    settings = request.app.state.settings
    context = _page_context(request, user, client)
    context.update(chat_id=chat_id, messages=[], title="New chat")
    if chat_id is not None:
        found = chat.get(settings, user["username"], client["id"], chat_id)
        if found is None:
            raise HTTPException(404, "No such chat.")
        context.update(
            title=found["title"],
            pinned=bool(found["pinned"]),
            messages=_render_ready(chat.messages(settings, chat_id)),
        )
    context.update(extra)
    return _page(request, "chat.html", status, **context)


def _client_of_chat(request, user, chat_id: int) -> dict:
    settings = request.app.state.settings
    for client in care.CLIENTS:
        if chat.owns(settings, user["username"], client["id"], chat_id):
            return client
    raise HTTPException(404, "No such chat.")


def _render_ready(stored: list[dict]) -> list[dict]:
    """Add what the template needs to show an answer: text pieces and its sources."""
    for message in stored:
        result = message["data"].get("answer")
        if result is None:
            continue
        by_id = {hit.chunk.id: hit.chunk for hit in result.hits}
        message["segments"] = answering.segments(result.text)
        message["sources"] = [by_id[ref] for ref in result.cited if ref in by_id]
        message["searched"] = len(result.hits)
        message["warnings"] = result.warnings
        # Nothing answered it: show what was checked, so it isn't a dead end.
        if not message["sources"] and answering.NOT_MENTIONED in result.text:
            message["closest"] = [hit.chunk for hit in result.hits[:CLOSEST]]
    return stored


def _earlier(stored: list[dict]) -> tuple[str, str]:
    """The previous question, and the last few turns as plain text for the model."""
    turns, previous = [], ""
    for message in stored[-EARLIER_TURNS * 2 :]:
        text = answering.CITATION.sub("", message["text"]).strip()
        turns.append(
            f"{'Therapist' if message['role'] == 'user' else 'Throughline'}: {text}"
        )
    for message in reversed(stored):
        if message["role"] == "user" and message["kind"] == "question":
            previous = message["text"]
            break
    return "\n".join(turns), previous


def is_follow_up(message: str) -> bool:
    return bool(FOLLOW_UP.search(message)) or len(message.split()) <= 4


def _no_placeholders(client: dict) -> None:
    """Placeholder clients have no transcripts, so nothing can be asked or added."""
    if client.get("placeholder"):
        raise HTTPException(
            409, f"{client['name']} is a placeholder with no transcripts in this demo."
        )


def _reply(request, user, client: dict, message: str, chat_id: int | None) -> int:
    """Store the message and Throughline's reply. Returns the chat's id."""
    _no_placeholders(client)
    settings = request.app.state.settings
    index = request.app.state.rag
    stored = []
    if chat_id is not None:
        if not chat.owns(settings, user["username"], client["id"], chat_id):
            raise HTTPException(404, "No such chat.")
        stored = chat.messages(settings, chat_id)
    else:
        chat_id = chat.start(settings, user["username"], client["id"], message)

    if PEOPLE_QUESTION.search(message):
        chat.add(settings, chat_id, "user", "people", message)
        found = index.people()
        listed = [
            {"name": p["name"], "role": p["role"], "sessions": p["sessions"]}
            for p in found
        ]
        text = (
            f"People {client['name']} has talked about, across {len(index.sessions())} sessions:"
            if listed
            else "No people have been learned from the transcripts yet."
        )
        chat.add(settings, chat_id, "assistant", "people", text, {"people": listed})
        return chat_id

    chat.add(settings, chat_id, "user", "question", message)
    earlier, previous = _earlier(stored)
    query = message
    if previous and is_follow_up(message):
        query = f"{previous} {message}"
    query = people.expand(query, index.people())
    hits = index.retrieve(query, method="hybrid", k=TOP_K)
    result = answering.answer(message, hits, earlier=earlier)
    chat.add(settings, chat_id, "assistant", "answer", result.text, answer=result)
    return chat_id


async def _import(request, upload: UploadFile, client: dict, chat_id, user) -> int:
    """Import a transcript dropped into the chat and reply with what changed."""
    _no_placeholders(client)
    settings = request.app.state.settings
    index = request.app.state.rag
    if chat_id is not None and not chat.owns(
        settings, user["username"], client["id"], chat_id
    ):
        raise HTTPException(404, "No such chat.")
    name = (upload.filename or "transcript.md")[:80]
    try:
        text = await _read_upload(upload)
        session = parse(text)
    except ValueError as error:
        if chat_id is None:
            chat_id = chat.start(
                settings, user["username"], client["id"], f"Upload {name}"
            )
        chat.add(settings, chat_id, "user", "upload", name)
        chat.add(
            settings, chat_id, "assistant", "error", f"I couldn't add {name}. {error}"
        )
        return chat_id
    if chat_id is None:
        chat_id = chat.start(
            settings, user["username"], client["id"], f"Added {session.id}"
        )
    chat.add(settings, chat_id, "user", "upload", name)
    status = index.import_transcript(session)
    people.fill(index)
    saved = uploads_dir(settings) / f"{session.id}.md"
    saved.write_text(text, encoding="utf-8")
    private_file(saved)
    _, chunks = index.session(session.id)
    words = {
        "added": f"Added session {session.number} ({session.date}) with {len(chunks)} passages. You can ask about it now.",
        "updated": f"Replaced session {session.number} with this version ({len(chunks)} passages). Its old passages were removed.",
        "unchanged": f"Session {session.number} is already here with identical text, so nothing changed.",
    }
    chat.add(
        settings,
        chat_id,
        "assistant",
        "import",
        words[status],
        {"session_id": session.id, "status": status},
    )
    return chat_id


def _fragment(request, user, client: dict, chat_id: int, count: int) -> dict:
    """The last ``count`` messages as HTML, for chat.js to add without a reload."""
    settings = request.app.state.settings
    stored = _render_ready(chat.messages(settings, chat_id))[-count:]
    template = request.app.state.templates.get_template("partials/chat_messages.html")
    found = chat.get(settings, user["username"], client["id"], chat_id)
    return {
        "chat_id": chat_id,
        "title": found["title"],
        "url": f"/chat/{chat_id}",
        "html": template.render(messages=stored, request=request),
    }


def _matching(name: str) -> list[dict]:
    """Clients whose full name contains what was typed."""
    name = " ".join(name.split()).lower()
    return [c for c in care.CLIENTS if name and name in c["name"].lower()]


# ---- pages -----------------------------------------------------------------


@router.get("/chat", include_in_schema=False)
def chat_home(request: Request, q: str = ""):
    """After login: a chat that asks which client the conversation is about."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _picker(request, user, q.strip()[:80])


@router.get("/clients/{client_id}", include_in_schema=False)
def client_space(request: Request, client_id: str, switched_from: str = ""):
    """A client's space: a new chat about them, with their chats and sessions beside it."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    client = _client_or_404(client_id)
    previous = care.find_client(switched_from)
    if previous is not None and previous["id"] != client["id"]:
        previous = {**previous, "initials": _initials(previous["name"])}
    else:
        previous = None
    return _chat_page(request, user, client, switched=previous)


@router.get("/chat/{chat_id}", include_in_schema=False)
def chat_open(request: Request, chat_id: int):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _chat_page(request, user, _client_of_chat(request, user, chat_id), chat_id)


@router.post("/chat", include_in_schema=False)
def chat_send(
    request: Request,
    message: FormText = "",
    chat_id: FormText = "",
    client_id: FormText = "",
    csrf_token: FormText = "",
):
    """Without JavaScript: send, then reload the chat so a refresh doesn't resend.

    With no client open yet, what was typed is a client's name.
    """
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    message = message.strip()
    if not client_id:
        found = _matching(message)
        if len(found) == 1:
            return RedirectResponse(f"/clients/{found[0]['id']}", status_code=303)
        if found:
            return _picker(request, user, message[:80])
        return _picker(
            request,
            user,
            status=422,
            error=f"No client named \u201c{message[:80]}\u201d. Check the spelling, or pick from the list.",
        )
    client = _client_or_404(client_id)
    current = int(chat_id) if chat_id.isdigit() else None
    if not 2 <= len(message) <= MAX_QUESTION:
        return _chat_page(
            request,
            user,
            client,
            current,
            422,
            error=f"Write a message between 2 and {MAX_QUESTION} characters.",
        )
    current = _reply(request, user, client, message, current)
    return RedirectResponse(f"/chat/{current}#latest", status_code=303)


@router.post("/chat/upload", include_in_schema=False)
async def chat_upload(
    request: Request,
    transcript: Annotated[UploadFile, File()],
    chat_id: FormText = "",
    client_id: FormText = "",
    csrf_token: FormText = "",
):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    client = _client_or_404(client_id)
    current = await _import(
        request, transcript, client, int(chat_id) if chat_id.isdigit() else None, user
    )
    return RedirectResponse(f"/chat/{current}#latest", status_code=303)


@router.post("/chat/{chat_id}/pin", include_in_schema=False)
def chat_pin(
    request: Request, chat_id: int, pinned: FormText = "1", csrf_token: FormText = ""
):
    """Pin a chat to the top of the client's chats, or unpin it."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    client = _client_of_chat(request, user, chat_id)
    chat.set_pinned(
        request.app.state.settings,
        user["username"],
        client["id"],
        chat_id,
        pinned == "1",
    )
    return RedirectResponse(f"/chat/{chat_id}", status_code=303)


@router.post("/chat/{chat_id}/delete", include_in_schema=False)
def chat_delete(request: Request, chat_id: int, csrf_token: FormText = ""):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    client = _client_of_chat(request, user, chat_id)
    chat.delete(request.app.state.settings, user["username"], client["id"], chat_id)
    return RedirectResponse(f"/clients/{client['id']}", status_code=303)


# ---- JSON for chat.js ------------------------------------------------------


@router.post("/api/chat")
def api_chat(
    request: Request,
    payload: ChatInput,
    user: Annotated[dict, Depends(care.require_care)],
    x_csrf_token: Annotated[str | None, Header()] = None,
):
    """Send one message; returns the new messages as HTML and the chat's address.

    A new chat names its client; a follow-up names its chat, which has one.
    """
    security.require_csrf(request, x_csrf_token)
    if payload.chat_id is not None:
        client = _client_of_chat(request, user, payload.chat_id)
    elif payload.client_id:
        client = _client_or_404(payload.client_id)
    else:
        raise HTTPException(422, "Pick a client first.")
    chat_id = _reply(request, user, client, payload.message.strip(), payload.chat_id)
    return _fragment(request, user, client, chat_id, 2)


@router.post("/api/chat/upload")
async def api_chat_upload(
    request: Request,
    user: Annotated[dict, Depends(care.require_care)],
    transcript: Annotated[UploadFile, File()],
    chat_id: FormText = "",
    client_id: FormText = "",
    x_csrf_token: Annotated[str | None, Header()] = None,
):
    security.require_csrf(request, x_csrf_token)
    client = _client_or_404(client_id)
    current = await _import(
        request, transcript, client, int(chat_id) if chat_id.isdigit() else None, user
    )
    return _fragment(request, user, client, current, 2)


@router.get("/api/passages/{passage_id}")
def api_passage(
    request: Request,
    passage_id: str,
    _user: Annotated[dict, Depends(care.require_care)],
):
    """One passage with the exchange before and after it, for the source panel."""
    if not PASSAGE_ID.fullmatch(passage_id):
        raise HTTPException(404, "No such passage.")
    found = request.app.state.rag.session(passage_id[:3])
    if found is None:
        raise HTTPException(404, "No such passage.")
    document, chunks = found
    for position, chunk in enumerate(chunks):
        if chunk.id == passage_id:
            nearby = chunks[max(position - 1, 0) : position + 2]
            return JSONResponse(
                {
                    "session": document,
                    "focus": passage_id,
                    "url": f"/sessions/{document['id']}#{passage_id}",
                    "passages": [
                        {"id": c.id, "start": c.start, "text": c.text} for c in nearby
                    ],
                }
            )
    raise HTTPException(404, "No such passage.")
