"""Answer only from retrieved passages, cite them, and say so when they don't cover it."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as Late
from dataclasses import dataclass, field
import os
import re

import httpx

from app.rag.store import Hit

NOT_MENTIONED = "The transcripts don't mention this."
CITATION = re.compile(r"\[(S\d{2}-[CF]\d{3})\]")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-20b"
MAX_OUTPUT_TOKENS = 500
# Each request gives up after 15 s without data; the whole answer after 25 s,
# so the Ask button can never spin forever on a slow or stuck model call.
REQUEST_TIMEOUT = httpx.Timeout(15.0, connect=5.0)
ANSWER_DEADLINE = 25.0
NO_RESPONSE = (
    "The answer service didn't respond in time. The passages below are what "
    "retrieval found."
)
EMPTY_RESPONSE = (
    "The answer service returned no answer. The passages below are what "
    "retrieval found."
)
_calls = ThreadPoolExecutor(max_workers=4, thread_name_prefix="groq")

SYSTEM_PROMPT = f"""You help a therapist recall what one client said in past sessions.
You get numbered transcript passages. Answer ONLY from those passages.

Rules:
- Put the passage ID in square brackets after every claim, like [S02-C004].
- Use only IDs that appear in the passages. Never invent an ID.
- Do not add any detail that is not in a passage: no diagnoses, no conditions,
  no medications, doses, dates or people that the passages do not state.
- If the passages do not answer the question, reply exactly: {NOT_MENTIONED}
- For "how many" or "ever" questions, add one sentence saying you can only see
  the passages retrieved for this question, not every session.
- Say what the client actually said or what happened, in plain words, then cite
  it. A citation alone is not an answer: "She was up until 3 a.m. most nights
  [S02-C004]" is right; "She mentioned it in [S02-C004]" is not.
- Be brief: a few sentences or a short list, in session order."""


@dataclass
class Answer:
    """What the page shows: the answer, the passages behind it, and any warnings."""

    text: str
    hits: list[Hit]
    cited: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    generated: bool = False
    model: str = ""  # which model wrote the answer, when one did
    context: str = (
        ""  # the exact passages text sent to the model, for evaluation records
    )


def _passages(hits: list[Hit]) -> str:
    return "\n\n".join(
        f"[{hit.chunk.id}] (session {hit.chunk.session_number}, "
        f"{hit.chunk.session_date}, starts {hit.chunk.start})\n{hit.chunk.text}"
        for hit in hits
    )


def model_name() -> str:
    return os.environ.get("GROQ_MODEL", DEFAULT_MODEL)


def _call_groq(question: str, hits: list[Hit], key: str) -> str:
    """One chat completion. Retries once without optional fields if Groq rejects them."""
    body = {
        "model": model_name(),
        "temperature": 0,
        "max_completion_tokens": MAX_OUTPUT_TOKENS,
        "reasoning_effort": "low",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Passages:\n\n{_passages(hits)}\n\nQuestion: {question}",
            },
        ],
    }
    headers = {"Authorization": f"Bearer {key}"}
    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        response = client.post(GROQ_URL, json=body, headers=headers)
        if response.status_code == 400:
            body.pop("reasoning_effort", None)
            response = client.post(GROQ_URL, json=body, headers=headers)
        response.raise_for_status()
    # A reasoning model that runs out of tokens can return no content at all.
    return (response.json()["choices"][0]["message"].get("content") or "").strip()


def check_citations(text: str, hits: list[Hit]) -> tuple[list[str], list[str]]:
    """Which IDs the answer cites, and warnings for IDs that were never retrieved."""
    retrieved = {hit.chunk.id for hit in hits}
    cited = list(dict.fromkeys(CITATION.findall(text)))
    warnings = []
    invented = [chunk_id for chunk_id in cited if chunk_id not in retrieved]
    if invented:
        warnings.append(
            "The answer cites passages that were not retrieved: " + ", ".join(invented)
        )
    if not cited and NOT_MENTIONED not in text:
        warnings.append("The answer has no citations. Check it against the passages.")
    return [chunk_id for chunk_id in cited if chunk_id in retrieved], warnings


def answer(question: str, hits: list[Hit], generate=None) -> Answer:
    """Generate from retrieved passages only; with no key, show the passages alone."""
    if not hits:
        return Answer(text=NOT_MENTIONED, hits=[])
    key = os.environ.get("GROQ_API_KEY", "")
    if generate is None and not key:
        return Answer(
            text="Answer generation is off (no GROQ_API_KEY is set). "
            "The passages below are what retrieval found.",
            hits=hits,
        )
    call = generate or (lambda q, h: _call_groq(q, h, key))
    try:
        text = _calls.submit(call, question, hits).result(timeout=ANSWER_DEADLINE)
    except Late:
        return Answer(text=NO_RESPONSE, hits=hits)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        return Answer(text=NO_RESPONSE, hits=hits)
    if not text:
        return Answer(text=EMPTY_RESPONSE, hits=hits)
    cited, warnings = check_citations(text, hits)
    return Answer(
        text=text,
        hits=hits,
        cited=cited,
        warnings=warnings,
        generated=True,
        model="test" if generate is not None else model_name(),
        context=_passages(hits),
    )


def segments(text: str) -> list[tuple[str, str | None]]:
    """Split answer text into (text, chunk_id) pieces so citations become links."""
    pieces, position = [], 0
    for match in CITATION.finditer(text):
        if match.start() > position:
            pieces.append((text[position : match.start()], None))
        pieces.append((match.group(1), match.group(1)))
        position = match.end()
    if position < len(text):
        pieces.append((text[position:], None))
    return pieces
