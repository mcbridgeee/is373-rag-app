"""Ask, read and upload a client's sessions: therapists on the client's care team only.

Admins are refused here on purpose: they manage access, not records.
"""

from typing import Annotated, Literal

from fastapi.responses import RedirectResponse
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
from pydantic import BaseModel, ConfigDict, Field

from app import care, history, security
from app.features.accounts import _page
from app.private_files import private_directory, private_file
from app.rag import answer as answering, people
from app.rag.corpus import parse

router = APIRouter()
FormText = Annotated[str, Form()]
MAX_QUESTION = 300
MAX_UPLOAD_BYTES = 200_000
TOP_K = 8  # with hybrid retrieval; see Index.hybrid for the recall numbers
EXAMPLES = (
    "Has the client talked about trouble sleeping?",
    "What coping strategies have we tried?",
    "How has her relationship with her sister changed?",
    "What medication is she on?",
)


class AskInput(BaseModel):
    """A question and which retriever to use. Unknown fields are rejected."""

    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=MAX_QUESTION)
    method: Literal["hybrid", "vector", "keyword"] = "hybrid"


def _refusal(request):
    """The page shown to admins and to therapists without access."""

    def render(status, message, user):
        return _page(request, "refused.html", status, user=user, message=message)

    return render


def _run(request: Request, question: str, method: str) -> answering.Answer:
    index = request.app.state.rag
    query = people.expand(question.strip(), index.people())
    hits = index.retrieve(query, method=method, k=TOP_K)
    return answering.answer(question.strip(), hits)


def _as_json(result: answering.Answer) -> dict:
    return {
        "answer": result.text,
        "generated": result.generated,
        "cited": result.cited,
        "warnings": result.warnings,
        "passages": [
            {
                "id": hit.chunk.id,
                "session": hit.chunk.session_id,
                "date": hit.chunk.session_date,
                "start": hit.chunk.start,
                "score": round(hit.score, 4),
                "url": f"/sessions/{hit.chunk.session_id}#{hit.chunk.id}",
                "text": hit.chunk.text,
            }
            for hit in result.hits
        ],
    }


@router.post("/api/ask")
def api_ask(
    request: Request,
    payload: AskInput,
    _user: Annotated[dict, Depends(care.require_care)],
    x_csrf_token: Annotated[str | None, Header()] = None,
):
    """401 before login, 403 for admins and for therapists without access."""
    security.require_csrf(request, x_csrf_token)
    return _as_json(_run(request, payload.question, payload.method))


def _context(request: Request, result: answering.Answer, passage_id: str | None):
    """The transcript around one passage: the exchange before, it, and the one after."""
    ids = [hit.chunk.id for hit in result.hits]
    if passage_id not in ids:
        passage_id = result.cited[0] if result.cited else (ids[0] if ids else None)
    if passage_id is None:
        return None
    found = request.app.state.rag.session(passage_id[:3])
    if found is None:
        return None
    document, chunks = found
    for index, chunk in enumerate(chunks):
        if chunk.id == passage_id:
            return {
                "document": document,
                "id": passage_id,
                "chunks": chunks[max(index - 1, 0) : index + 2],
            }
    # A fixed-size passage, or one whose session was re-uploaded: show it alone.
    hit = next(h for h in result.hits if h.chunk.id == passage_id)
    return {"document": document, "id": passage_id, "chunks": [hit.chunk]}


def copy_text(question: str, result: answering.Answer) -> str:
    """Plain text for pasting into session notes: question, answer, then each source."""
    by_id = {hit.chunk.id: hit.chunk for hit in result.hits}
    sources = [
        f"[{ref}] Session {by_id[ref].session_number}, {by_id[ref].session_date}, at {by_id[ref].start}"
        for ref in result.cited
        if ref in by_id
    ]
    lines = [f"Q: {question}", f"A: {result.text}"]
    if sources:
        lines += ["", "Sources:", *sources]
    return "\n".join(lines)


def _ask_page(request, user, status=200, saved=None, passage=None, **extra):
    """Render the Ask page: history on the left, the answer, and the transcript panel."""
    settings = request.app.state.settings
    context = {
        "user": user,
        "client": care.CLIENT,
        "method": "hybrid",
        "history": history.recent(settings, user["username"], care.CLIENT["id"]),
        "sessions": request.app.state.rag.sessions(),
        "examples": EXAMPLES,
        "flag_reasons": history.FLAG_REASONS,
        **extra,
    }
    if saved is not None:
        result = saved["result"]
        context.update(
            ask_id=saved["id"],
            asked=saved["question"],
            method=saved["method"],
            result=result,
            segments=answering.segments(result.text),
            cited=set(result.cited),
            context=_context(request, result, passage),
            copy_text=copy_text(saved["question"], result),
        )
    return _page(request, "ask.html", status, **context)


@router.get("/ask", include_in_schema=False)
def ask_page(request: Request):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _ask_page(request, user)


@router.get("/ask/{ask_id}", include_in_schema=False)
def ask_saved(request: Request, ask_id: int, p: str | None = None, flagged: int = 0):
    """Reopen one of your own past answers; p picks the passage shown in context."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    saved = history.get(
        request.app.state.settings, user["username"], care.CLIENT["id"], ask_id
    )
    if saved is None:
        raise HTTPException(404, "No such question in your history.")
    return _ask_page(request, user, saved=saved, passage=p, flagged=bool(flagged))


def _safe_back(back: str, fallback: str = "/ask") -> str:
    """Only return to an Ask page on this site."""
    return back if back.startswith("/ask") and "//" not in back else fallback


def _history_change(request: Request, ask_id: int, csrf_token: str, change):
    """Pin, unpin or delete one of your own saved questions. Returns a refusal or None."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    settings = request.app.state.settings
    if not change(settings, user["username"], care.CLIENT["id"], ask_id):
        raise HTTPException(404, "No such question in your history.")
    return None


@router.post("/ask/{ask_id}/pin", include_in_schema=False)
def ask_pin(
    request: Request,
    ask_id: int,
    csrf_token: FormText = "",
    pinned: FormText = "1",
    back: FormText = "",
):
    def change(settings, username, client_id, item):
        return history.set_pinned(settings, username, client_id, item, pinned == "1")

    refused = _history_change(request, ask_id, csrf_token, change)
    return refused or RedirectResponse(_safe_back(back), status_code=303)


@router.post("/ask/{ask_id}/delete", include_in_schema=False)
def ask_delete(
    request: Request, ask_id: int, csrf_token: FormText = "", back: FormText = ""
):
    refused = _history_change(request, ask_id, csrf_token, history.delete)
    if refused:
        return refused
    # Deleting the answer you're looking at leaves nothing to go back to.
    if back.split("?")[0] == f"/ask/{ask_id}":
        back = "/ask"
    return RedirectResponse(_safe_back(back), status_code=303)


@router.post("/ask/{ask_id}/flag", include_in_schema=False)
def ask_flag(
    request: Request,
    ask_id: int,
    csrf_token: FormText = "",
    reason: FormText = "",
    note: FormText = "",
):
    """Report a bad answer. Flags feed the evaluation record (python -m app.manage flags)."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    settings = request.app.state.settings
    saved = history.get(settings, user["username"], care.CLIENT["id"], ask_id)
    if saved is None:
        raise HTTPException(404, "No such question in your history.")
    try:
        history.flag(
            settings,
            user["username"],
            care.CLIENT["id"],
            saved["question"],
            saved["result"].text,
            reason,
            note.strip(),
        )
    except ValueError:
        return _ask_page(request, user, 422, saved=saved, error="Pick a reason.")
    return RedirectResponse(f"/ask/{ask_id}?flagged=1", status_code=303)


@router.post("/ask", include_in_schema=False)
def ask_submit(
    request: Request,
    question: FormText = "",
    method: FormText = "hybrid",
    csrf_token: FormText = "",
):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    try:
        security.require_csrf(request, csrf_token)
        payload = AskInput(question=question, method=method)
    except HTTPException as error:
        return _ask_page(request, user, error.status_code, error=error.detail)
    except ValueError:
        return _ask_page(
            request,
            user,
            422,
            error=f"Ask a question between 3 and {MAX_QUESTION} characters.",
        )
    result = _run(request, payload.question, payload.method)
    ask_id = history.save(
        request.app.state.settings,
        user["username"],
        care.CLIENT["id"],
        payload.question,
        payload.method,
        result,
    )
    # Redirect so a refresh reopens the answer instead of asking again.
    return RedirectResponse(f"/ask/{ask_id}", status_code=303)


@router.get("/sessions", include_in_schema=False)
def sessions_page(request: Request):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _page(
        request,
        "sessions.html",
        user=user,
        client=care.CLIENT,
        sessions=request.app.state.rag.sessions(),
    )


@router.get("/sessions/{session_id}", include_in_schema=False)
def session_page(request: Request, session_id: str):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    found = request.app.state.rag.session(session_id)
    if found is None:
        raise HTTPException(404, "No such session.")
    document, chunks = found
    return _page(request, "session.html", user=user, document=document, chunks=chunks)


# ---- memory: the people the app has learned ------------------------------


def _memory_page(request, user, status=200, **extra):
    index = request.app.state.rag
    return _page(
        request,
        "memory.html",
        status,
        user=user,
        client=care.CLIENT,
        people=index.people(),
        hidden=index.people(hidden=True),
        **extra,
    )


@router.get("/memory", include_in_schema=False)
def memory_page(request: Request):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _memory_page(request, user)


@router.post("/memory", include_in_schema=False)
def memory_change(
    request: Request,
    action: FormText = "",
    name: FormText = "",
    role: FormText = "",
    csrf_token: FormText = "",
):
    """Save, add, remove or restore one person. Edits survive re-reading the transcripts."""
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    security.require_csrf(request, csrf_token)
    index = request.app.state.rag
    name, role = name.strip(), role.strip().lower()
    known = {p["name"]: p for p in index.people() + index.people(hidden=True)}
    if action in ("save", "add"):
        if not (1 < len(name) <= 40) or not people.ROLE.match(role):
            return _memory_page(
                request,
                user,
                422,
                error="Give a name and a one-word role in lowercase, like sister or boss.",
            )
        index.edit_person(name, user["username"], role=role)
    elif action == "remove" and name in known:
        if known[name]["source"] == "added":
            index.forget_edit(name)
        else:
            index.edit_person(name, user["username"], hidden=True)
    elif action == "restore" and name in known:
        index.edit_person(name, user["username"], hidden=False)
    elif action == "reset" and name in known:
        index.forget_edit(name)
    else:
        raise HTTPException(400, "Unknown change.")
    return RedirectResponse("/memory", status_code=303)


# ---- upload --------------------------------------------------------------


def uploads_dir(settings):
    """Uploaded transcripts live beside the indexes, in the private data volume."""
    path = settings.rag_dir.parent / "uploads"
    private_directory(path)
    return path


async def _read_upload(upload: UploadFile) -> str:
    """Check the file before anything is stored. Raises ValueError with a reason."""
    if not (upload.filename or "").lower().endswith(".md"):
        raise ValueError("Upload a Markdown (.md) transcript file.")
    data = await upload.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("That file is over 200 KB. Upload one session at a time.")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("The file must be UTF-8 text.") from None


@router.get("/upload", include_in_schema=False)
def upload_page(request: Request):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    return _page(request, "upload.html", user=user, client=care.CLIENT)


@router.post("/upload", include_in_schema=False)
async def upload_submit(
    request: Request,
    transcript: Annotated[UploadFile, File()],
    csrf_token: FormText = "",
):
    user, refused = care.page_access(request, _refusal(request))
    if refused:
        return refused
    try:
        security.require_csrf(request, csrf_token)
        text = await _read_upload(transcript)
        session = parse(text)
    except HTTPException as error:
        return _page(
            request,
            "upload.html",
            error.status_code,
            user=user,
            client=care.CLIENT,
            error=error.detail,
        )
    except ValueError as error:
        return _page(
            request, "upload.html", 422, user=user, client=care.CLIENT, error=str(error)
        )
    settings = request.app.state.settings
    status = request.app.state.rag.import_transcript(session)
    people.fill(request.app.state.rag)  # learn who this session mentions
    # Keep the file so a restart re-imports the same version (see main.py).
    saved = uploads_dir(settings) / f"{session.id}.md"
    saved.write_text(text, encoding="utf-8")
    private_file(saved)
    messages = {
        "added": f"Added {session.id}. It is now searchable.",
        "updated": f"Replaced {session.id} with this version; its old passages were removed.",
        "unchanged": f"{session.id} is already imported with identical text. Nothing changed.",
    }
    return _page(
        request,
        "upload.html",
        user=user,
        client=care.CLIENT,
        notice=messages[status],
        session_id=session.id,
    )
