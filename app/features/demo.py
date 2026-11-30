"""A public, read-only sample answer, so visitors can see the app without an account.

It shows one fixed question about the fictional client. The answer is written
once per server start (one model call), then reused, so the page can't be used
to run up model costs.
"""

from datetime import date
import threading

from fastapi import APIRouter, Request

from app.rag import answer as answering

router = APIRouter()
SAMPLE_QUESTION = "Has the client talked about trouble sleeping?"
SAMPLE_METHOD = "vector"
_lock = threading.Lock()


def sample_hits(app):
    """The passages retrieval finds for the sample question (no model call)."""
    if getattr(app.state, "sample_hits", None) is None:
        app.state.sample_hits = app.state.rag.retrieve(
            SAMPLE_QUESTION, method=SAMPLE_METHOD, k=5
        )
    return app.state.sample_hits


def sample_answer(app):
    """The answer, generated at most once per server start when it succeeds."""
    with _lock:
        cached = getattr(app.state, "sample_answer", None)
        if cached is not None:
            return cached
        result = answering.answer(SAMPLE_QUESTION, sample_hits(app))
        saved = {"result": result, "on": date.today().isoformat()}
        if result.generated or "GROQ_API_KEY" in result.text:
            app.state.sample_answer = saved  # don't keep a temporary failure
        return saved


def landing_context(app) -> dict:
    """The sample answer shown inside the landing page's product window."""
    result = sample_answer(app)["result"]
    cited = set(result.cited)
    hits = sorted(result.hits, key=lambda hit: hit.chunk.id not in cited)[:2]
    return {
        "sample_question": SAMPLE_QUESTION,
        "sample_result": result,
        "sample_segments": answering.segments(result.text),
        "sample_cited": cited,
        "sample_hits": hits,
        "examples": (
            "What coping strategies have we tried?",
            "How has her relationship with her sister changed?",
            "What medication is she on?",
        ),
    }


@router.get("/demo", include_in_schema=False)
def demo_page(request: Request):
    saved = sample_answer(request.app)
    result = saved["result"]
    note = (
        f"Written by {result.model} on {saved['on']} from the passages below."
        if result.generated
        else ""
    )
    return request.app.state.templates.TemplateResponse(
        request=request,
        name="demo.html",
        context={
            "question": SAMPLE_QUESTION,
            "method": SAMPLE_METHOD,
            "result": result,
            "segments": answering.segments(result.text),
            "cited": set(result.cited),
            "context": None,
            "generated_note": note,
        },
    )
