"""Retrieval and ask checks, mapped to the stories in the planning doc.

These run with the word-hashing test embedder, so they check the plumbing
(import, IDs, filters, access, citations), not real vector-search quality.
Q1-Q6 quality is measured with the real model by scripts/evaluate.py.
"""

from dataclasses import replace
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from app.rag import answer as answering
from app.rag.corpus import exchange_chunks, fixed_chunks, load_directory, parse
from app.rag.store import Index, keyword_query

ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "a long enough test passphrase"


def _login(client):
    from app import security  # pylint: disable=import-outside-toplevel

    from app import care  # pylint: disable=import-outside-toplevel

    security.signup(client.app.state.settings, "therapist", PASSPHRASE)
    care.change(client.app.state.settings, "test-admin", "therapist", grant=True)
    token = client.get("/api/csrf").json()["csrf_token"]
    response = client.post(
        "/api/login",
        json={"username": "therapist", "password": PASSPHRASE},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200
    return client.get("/api/csrf").json()["csrf_token"]


# ---- import --------------------------------------------------------------


def test_frontmatter_is_metadata_and_never_indexed():
    """planted_content holds the answers; it must not reach any index."""
    transcripts = load_directory(ROOT / "corpus")
    assert [t.id for t in transcripts] == ["S01", "S02", "S03", "S04", "S05", "S06"]
    for transcript in transcripts:
        assert "planted_content" not in transcript.body
        assert transcript.body.startswith("[00:00:")
        assert set(transcript.meta) <= {
            "id",
            "document",
            "session_date",
            "client",
            "therapist",
        }
    s02 = next(t for t in transcripts if t.id == "S02")
    assert "sleep" not in s02.body.lower()


def test_exchange_chunks_keep_question_and_answer_together():
    transcript = load_directory(ROOT / "corpus")[1]
    chunks = exchange_chunks(transcript)
    assert chunks[0].id == "S02-C001"
    assert all(
        c.text.splitlines()[0].split("] ")[1].startswith("Dr. Thorne") for c in chunks
    )
    assert any("Jenny:" in c.text for c in chunks)
    assert {c.session_date for c in chunks} == {"2026-09-14"}


def test_fixed_chunks_are_about_500_characters():
    transcript = load_directory(ROOT / "corpus")[0]
    chunks = fixed_chunks(transcript)
    assert all(len(c.text) <= 500 for c in chunks)
    assert chunks[0].id == "S01-F001" and chunks[0].start == "00:00:06"


def test_bad_frontmatter_is_rejected():
    with pytest.raises(ValueError):
        parse("no frontmatter here")
    with pytest.raises(ValueError):
        parse("---\nid: nope\n---\n[00:00:01] A: hi")


def test_reimport_changes_nothing(tmp_path):
    """Story 4: importing the same transcript twice keeps the same chunks and IDs."""
    index = Index(tmp_path)
    first = index.import_directory(ROOT / "corpus")
    count, ids = index.chunk_count(), index.chunk_ids()
    second = index.import_directory(ROOT / "corpus")
    assert set(first.values()) == {"added"}
    assert set(second.values()) == {"unchanged"}
    assert index.chunk_count() == count and index.chunk_ids() == ids
    assert index._collection("exchange").count() == index.chunk_count("exchange")


def test_changed_transcript_replaces_its_old_chunks(tmp_path):
    index = Index(tmp_path)
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    original = (ROOT / "corpus" / "S06.md").read_text()
    (corpus / "S06.md").write_text(original)
    index.import_directory(corpus)
    shorter = original[: original.index("[00:02:30]")]
    (corpus / "S06.md").write_text(shorter)
    assert index.import_directory(corpus) == {"S06": "updated"}
    assert index._collection("exchange").count() == index.chunk_count("exchange")
    assert all(c.start < "00:02:30" for c in index.session("S06")[1])


# ---- retrieval -----------------------------------------------------------


def test_keyword_baseline_misses_s02_for_sleep(tmp_path):
    """The Q2 trap: the keyword baseline can't find 'up until 3 a.m.'."""
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    sessions = {h.chunk.session_id for h in index.keyword("trouble sleeping", k=20)}
    assert "S02" not in sessions
    assert {"S04", "S05", "S06"} <= sessions


def test_keyword_finds_exact_terms(tmp_path):
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    hits = index.keyword("Has the client mentioned sertraline?", k=10)
    assert hits and hits[0].chunk.session_id in {"S03", "S04", "S05", "S06"}
    assert index.keyword("What is the client's diagnosis?") == []


def test_keyword_query_ignores_punctuation_and_operators():
    assert keyword_query('sleep" OR NEAR(x') == '"sleep" OR "near"'
    assert keyword_query("has the client") == ""


def test_vector_search_filters_by_session_range(tmp_path):
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    hits = index.vector("sister Ashley", k=5, sessions=(4, 6))
    assert hits and all(4 <= h.chunk.session_number <= 6 for h in hits)


def test_hybrid_merges_both_retrievers(tmp_path):
    """Hybrid ranks by both lists, so exact-word hits and meaning hits both make it in."""
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    question = "Has the client mentioned sertraline?"
    hits = index.hybrid(question, k=8)
    ids = [h.chunk.id for h in hits]
    assert len(ids) == 8 == len(set(ids))
    assert all(h.method == "hybrid" for h in hits)
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)
    assert index.keyword(question, k=1)[0].chunk.id in ids
    assert index.vector(question, k=1)[0].chunk.id in ids
    assert index.retrieve(question)[0].method == "hybrid"


def test_hybrid_still_answers_when_keyword_finds_nothing(tmp_path):
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    assert index.keyword("What is the client's diagnosis?") == []
    assert len(index.hybrid("What is the client's diagnosis?", k=8)) == 8


# ---- answers -------------------------------------------------------------


def _hits(tmp_path):
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    return index.keyword("sertraline", k=3)


def test_no_passages_means_not_mentioned(tmp_path):
    result = answering.answer("What is the client's diagnosis?", [])
    assert result.text == answering.NOT_MENTIONED and not result.generated


def test_without_a_key_the_passages_are_still_shown(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    hits = _hits(tmp_path)
    result = answering.answer("sertraline?", hits)
    assert not result.generated and result.hits == hits


def test_invented_citations_are_flagged(tmp_path):
    hits = _hits(tmp_path)
    real = hits[0].chunk.id
    result = answering.answer(
        "sertraline?",
        hits,
        generate=lambda q, h: f"Started it [{real}], dose doubled [S09-C001].",
    )
    assert result.cited == [real]
    assert any("S09-C001" in w for w in result.warnings)


def test_uncited_answers_are_flagged(tmp_path):
    result = answering.answer(
        "x", _hits(tmp_path), generate=lambda q, h: "She has panic disorder."
    )
    assert any("no citations" in w for w in result.warnings)


def test_citations_become_link_segments():
    pieces = answering.segments("Yes [S02-C004] and later [S05-C002].")
    assert ("S02-C004", "S02-C004") in pieces and pieces[0] == ("Yes ", None)


# ---- pages and access ----------------------------------------------------


def test_logged_out_visitors_cannot_ask_or_read(client):
    """Story 5: only logged-in users see transcripts or ask."""
    assert client.post("/api/ask", json={"question": "sleep?"}).status_code == 401
    for path in ("/ask", "/sessions", "/sessions/S02"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == "/login"


def test_ask_api_returns_passages_with_session_links(client):
    """Story 2: every passage links to its session and exchange."""
    token = _login(client)
    response = client.post(
        "/api/ask",
        json={"question": "Has she mentioned sertraline?", "method": "keyword"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["passages"]
    first = body["passages"][0]
    assert first["url"] == f"/sessions/{first['session']}#{first['id']}"
    page = client.get(f"/sessions/{first['session']}")
    assert f'id="{first["id"]}"' in page.text


def test_ask_api_rejects_extra_fields_and_needs_csrf(client):
    token = _login(client)
    assert client.post("/api/ask", json={"question": "sleep?"}).status_code == 403
    bad = client.post(
        "/api/ask",
        json={"question": "sleep?", "method": "vector", "k": 50},
        headers={"X-CSRF-Token": token},
    )
    assert bad.status_code == 422


def test_ask_form_shows_answer_and_passages(client):
    _login(client)
    page = client.get("/ask")
    token = page.text.split('name="csrf_token" value="')[1].split('"')[0]
    response = client.post(
        "/ask",
        data={"question": "sertraline", "method": "keyword", "csrf_token": token},
    )
    assert response.status_code == 200
    assert "Evidence" in response.text and "S03-C" in response.text


def test_sessions_list_and_unknown_session(client):
    _login(client)
    assert "Session 6 transcript" in client.get("/sessions").text
    assert client.get("/sessions/S99").status_code == 404


def test_hosted_signup_is_closed(settings):
    closed = replace(settings, allow_signup=False)
    with TestClient(create_app(closed), base_url=closed.origin) as browser:
        assert browser.get("/signup").status_code == 403
        token = browser.get("/api/csrf").json()["csrf_token"]
        response = browser.post(
            "/api/signup",
            json={"username": "someone", "password": PASSPHRASE},
            headers={"X-CSRF-Token": token},
        )
        assert response.status_code == 403


def test_static_files_are_versioned_and_rechecked(client):
    """A deploy must never be hidden by a browser's stale copy of the CSS or logo."""
    page = client.get("/").text
    version = client.app.state.templates.env.globals["asset_version"]
    assert f"/static/site.css?v={version}" in page
    assert f"/static/logo.svg?v={version}" in page
    assert client.get("/static/site.css").headers["cache-control"] == "no-cache"


def test_evidence_cards_use_plain_words(client, monkeypatch):
    """Rank, readable date and time, and "Used in answer" instead of p1 / cited."""
    monkeypatch.setenv("GROQ_API_KEY", "test-only")
    monkeypatch.setattr(
        answering,
        "_call_groq",
        lambda question, hits, key: f"She started it [{hits[0].chunk.id}].",
    )
    _login(client)
    page = client.get("/ask")
    token = page.text.split('name="csrf_token" value="')[1].split('"')[0]
    response = client.post("/ask", data={"question": "sertraline", "csrf_token": token})
    assert response.status_code == 200
    html = response.text
    assert "meaning and exact words" in html
    assert "#1</span>" in html and "#8</span>" in html and "#9</span>" not in html
    assert "Used in answer" in html and ">cited<" not in html
    assert "into the session" in html and ", 2026 ·" in html


def test_readable_date_and_time():
    from app.main import (  # pylint: disable=import-outside-toplevel
        readable_date,
        readable_time,
    )

    assert readable_date("2026-09-14") == "Sep 14, 2026"
    assert readable_date("not a date") == "not a date"
    assert readable_time("00:01:03") == "1:03"
    assert readable_time("01:02:03") == "1:02:03"
    assert readable_time("1:03") == "1:03"


def test_people_are_learned_once_per_session_and_used_for_search(tmp_path):
    from app.rag import people  # pylint: disable=import-outside-toplevel

    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    calls = []

    def fake_model(body):
        calls.append(body)
        found = [{"name": "Ashley", "role": "sister"}] if "Ashley" in body else []
        # Names that are not in the transcript, and roles that are not one word, are dropped.
        found += [{"name": "Zed", "role": "boss"}, {"name": "Dr. Patel", "role": "primary care"}]
        return json.dumps({"people": found})

    assert people.fill(index, extract=fake_model) == 6
    assert people.fill(index, extract=fake_model) == 0  # nothing new to learn
    assert len(calls) == 6
    learned = index.people()
    assert [p["name"] for p in learned] == ["Ashley"] and learned[0]["role"] == "sister"
    assert people.expand("How is her sister?", learned) == "How is her sister? Ashley"
    assert people.expand("How are her sisters?", learned) == "How are her sisters? Ashley"
    assert people.expand("Did Ashley, her sister, call?", learned) == "Did Ashley, her sister, call?"
    assert people.expand("What about work?", learned) == "What about work?"


def test_people_need_a_key_or_an_extractor(tmp_path, monkeypatch):
    from app.rag import people  # pylint: disable=import-outside-toplevel

    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    assert people.fill(index) == 0 and index.people() == []
    assert people.clean("not json", "Ashley") == []



def test_therapist_edits_to_memory_win_and_survive_relearning(tmp_path):
    from app.rag import people  # pylint: disable=import-outside-toplevel

    index = Index(tmp_path)
    index.import_directory(ROOT / "corpus")
    found = '{"people": [{"name": "Ashley", "role": "sister"}, {"name": "Dr. Patel", "role": "psychiatrist"}]}'
    people.fill(index, extract=lambda body: found)
    index.edit_person("Ashley", "therapist", role="sibling")
    index.edit_person("Dr. Patel", "therapist", hidden=True)
    index.edit_person("Rosa", "therapist", role="aunt")
    by_name = {p["name"]: p for p in index.people()}
    assert by_name["Ashley"]["role"] == "sibling" and by_name["Ashley"]["source"] == "edited"
    assert by_name["Rosa"]["source"] == "added" and "Dr. Patel" not in by_name
    assert [p["name"] for p in index.people(hidden=True)] == ["Dr. Patel"]
    index.save_people("S01", "new-hash", [{"name": "Ashley", "role": "sister"}])
    assert {p["name"]: p["role"] for p in index.people()}["Ashley"] == "sibling"
    assert index.forget_edit("Ashley")
    assert {p["name"]: p["role"] for p in index.people()}["Ashley"] == "sister"


def test_memory_page_edits_people(client):
    token = _login(client)
    page = client.get("/memory")
    assert page.status_code == 200 and "What Throughline remembers" in page.text
    added = client.post(
        "/memory", data={"action": "add", "name": "Rosa", "role": "aunt", "csrf_token": token}
    )
    assert added.status_code == 200 and "Rosa" in added.text  # followed the redirect
    bad = client.post(
        "/memory", data={"action": "add", "name": "Rosa", "role": "Aunt Rosa", "csrf_token": token}
    )
    assert bad.status_code == 422
    client.post("/memory", data={"action": "remove", "name": "Rosa", "csrf_token": token})
    assert "Rosa" not in client.get("/memory").text
    assert "/memory" in client.get("/dashboard").text


def test_a_slow_or_empty_model_never_hangs_the_answer(tmp_path, monkeypatch):
    """A stuck model call gives up at the deadline; an empty one says so."""
    import time  # pylint: disable=import-outside-toplevel

    hits = _hits(tmp_path)
    monkeypatch.setattr(answering, "ANSWER_DEADLINE", 0.2)

    def stuck(question, passages):
        time.sleep(1)
        return "too late [S03-C001]"

    late = answering.answer("Is the client a good person?", hits, generate=stuck)
    assert late.text == answering.NO_RESPONSE and late.hits == hits
    empty = answering.answer("Is she ok?", hits, generate=lambda q, h: "")
    assert empty.text == answering.EMPTY_RESPONSE and not empty.generated

    def broken(question, passages):
        raise TypeError("content was None")

    assert answering.answer("x?", hits, generate=broken).text == answering.NO_RESPONSE


def _real_hits(ids):
    """Real corpus passages, exactly as the app chunks them."""
    from app.rag.store import Hit  # pylint: disable=import-outside-toplevel

    chunks = {
        chunk.id: chunk
        for transcript in load_directory(ROOT / "corpus")
        for chunk in exchange_chunks(transcript)
    }
    return [Hit(chunk=chunks[i], score=1.0, method="vector") for i in ids]


def test_a_detail_cited_to_the_wrong_session_is_flagged():
    """Ann's sleep answer (#21): "3 a.m." is in S02-C005, not the S01-C022 it cites."""
    hits = _real_hits(["S01-C022", "S02-C005", "S05-C002"])
    ann = (
        "In session 1 she described staying awake until 3 a.m. and feeling restless "
        "before bed [S01-C022]. In session 2 her alarm went off at six-thirty [S02-C005]. "
        "By session 5 she fell asleep before midnight [S05-C002]."
    )
    result = answering.answer("How has her sleep changed?", hits, generate=lambda q, h: ann)
    assert len(result.warnings) == 1
    assert "S01-C022" in result.warnings[0] and '"3"' in result.warnings[0]


def test_supported_sentences_and_number_words_pass():
    hits = _real_hits(["S02-C005", "S05-C002"])
    good = (
        "In session 2 she said she was up until 3 a.m. [S02-C005]. "
        "In session 5 she no longer stayed up until 3 [S05-C002]."
    )
    result = answering.answer("sleep?", hits, generate=lambda q, h: good)
    assert result.warnings == []


def test_naming_the_wrong_session_is_flagged():
    hits = _real_hits(["S02-C005"])
    result = answering.answer(
        "sleep?", hits, generate=lambda q, h: "In session 4 she was up late [S02-C005]."
    )
    assert any("session 4" in w for w in result.warnings)


def test_grouped_citations_become_separate_links():
    """Found in the Dec 3 run: "[S06-C010, S05-C002]" was neither linked nor checked."""
    hits = _real_hits(["S05-C002", "S06-C010"])
    result = answering.answer(
        "sleep?",
        hits,
        generate=lambda q, h: "Sertraline fixed her sleep [S06-C010, S05-C002].",
    )
    assert result.cited == ["S06-C010", "S05-C002"]
    assert "[S06-C010][S05-C002]" in result.text
    assert ("S05-C002", "S05-C002") in answering.segments(result.text)
