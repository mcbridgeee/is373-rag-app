"""Answer only from retrieved passages, cite them, and say so when they don't cover it."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as Late
from dataclasses import dataclass, field
import os
import re

import httpx

from app.rag.store import Hit

NOT_MENTIONED = "The transcripts don't mention this."
CITATION = re.compile(r"\[(S\d{2}-[CF]\d{3})\]")
# Models sometimes group IDs: [S06-C010, S05-C002] or [S06-C010; S05-C002].
CITATION_GROUP = re.compile(r"\[(S\d{2}-[CF]\d{3}(?:\s*[,;]\s*S\d{2}-[CF]\d{3})+)\]")


def split_citations(text: str) -> str:
    """Rewrite grouped citations as one bracket per ID so each links and is checked."""
    return CITATION_GROUP.sub(
        lambda m: "".join(f"[{i}]" for i in re.split(r"\s*[,;]\s*", m.group(1))),
        text,
    )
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
- Each sentence may only state what the passages it cites say. Never move a
  detail (a time, number, person or event) from one session to another. If a
  detail comes from a different passage, cite that passage for it or write a
  separate sentence. Name a session only if a cited passage is from it.
- Prefer the passage's own words over medical or technical terms it doesn't use.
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


EARLIER_RULE = (
    "Earlier in this chat (only to work out what the new question refers to; "
    "never cite or repeat it as evidence):"
)


def user_content(question: str, hits: list[Hit], earlier: str = "") -> str:
    """The user turn sent to the model: earlier turns if any, the passages, the question."""
    context = f"{EARLIER_RULE}\n{earlier}\n\n" if earlier else ""
    return f"{context}Passages:\n\n{_passages(hits)}\n\nQuestion: {question}"


def _call_groq(question: str, hits: list[Hit], key: str, earlier: str = "") -> str:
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
                "content": user_content(question, hits, earlier),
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


TIMESTAMP = re.compile(r"\[\d{2}:\d{2}:\d{2}\]")
NUMBER = re.compile(r"\b\d+\b")
SESSION = re.compile(r"\bsession\s+(\d+)\b", re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z(*-])|\n+")
NUMBER_WORDS = {
    word: str(value)
    for value, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
}


def _numbers(chunk) -> set[str]:
    """Numbers a passage states, in digits or words, plus its session and date."""
    text = TIMESTAMP.sub(" ", chunk.text).lower()
    found = {n.lstrip("0") or "0" for n in NUMBER.findall(text)}
    found |= {digit for word, digit in NUMBER_WORDS.items() if re.search(rf"\b{word}\b", text)}
    found |= {str(chunk.session_number)}
    found |= {part.lstrip("0") for part in str(chunk.session_date).split("-")}
    return found


def check_support(text: str, hits: list[Hit]) -> list[str]:
    """Warn when a sentence names a session or number its own citations don't contain.

    A citation can be a real retrieved passage and still not support the
    sentence it is attached to (issues #13 and #21). This catches the cheap,
    checkable part of that: session numbers and figures like "3 a.m." or "25 mg".
    """
    chunks = {hit.chunk.id: hit.chunk for hit in hits}
    warnings = []
    sentences, pending = [], ""
    # "3 a.m. and" or "Dr. Patel" can look like a sentence end, so a piece
    # without a citation joins the next one instead of being skipped.
    for piece in SENTENCE_END.split(text):
        pending = f"{pending} {piece}".strip()
        if CITATION.search(pending):
            sentences.append(pending)
            pending = ""
    for sentence in sentences:
        cited = [chunks[c] for c in CITATION.findall(sentence) if c in chunks]
        if not cited:
            continue
        plain = CITATION.sub(" ", sentence)
        sessions = {str(c.session_number) for c in cited}
        wrong_session = [n for n in SESSION.findall(plain) if n not in sessions]
        plain = SESSION.sub(" ", plain)
        allowed = set().union(*(_numbers(c) for c in cited))
        missing = [n for n in NUMBER.findall(plain) if (n.lstrip("0") or "0") not in allowed]
        if not wrong_session and not missing:
            continue
        ids = ", ".join(c.id for c in cited)
        problems = [f"session {n}" for n in wrong_session] + [f'"{n}"' for n in missing]
        short = plain.strip()
        short = short if len(short) <= 90 else short[:87].rstrip() + "..."
        warnings.append(
            f"Check this sentence against {ids}: it mentions {', '.join(problems)}, "
            f"which the cited passage doesn't. ({short})"
        )
    return warnings


def answer(question: str, hits: list[Hit], generate=None, earlier: str = "") -> Answer:
    """Generate from retrieved passages only; with no key, show the passages alone.

    ``earlier`` is the chat so far, so a follow-up like "did it help?" can be
    understood. Citations are still checked against this question's passages only.
    """
    if not hits:
        return Answer(text=NOT_MENTIONED, hits=[])
    key = os.environ.get("GROQ_API_KEY", "")
    if generate is None and not key:
        return Answer(
            text="Answer generation is off (no GROQ_API_KEY is set). "
            "The passages below are what retrieval found.",
            hits=hits,
        )
    if generate is not None:
        call = generate
    elif earlier:
        call = lambda q, h: _call_groq(q, h, key, earlier=earlier)  # noqa: E731
    else:
        call = lambda q, h: _call_groq(q, h, key)  # noqa: E731
    try:
        text = _calls.submit(call, question, hits).result(timeout=ANSWER_DEADLINE)
    except Late:
        return Answer(text=NO_RESPONSE, hits=hits)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        return Answer(text=NO_RESPONSE, hits=hits)
    if not text:
        return Answer(text=EMPTY_RESPONSE, hits=hits)
    text = split_citations(text)
    cited, warnings = check_citations(text, hits)
    warnings += check_support(text, hits)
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
