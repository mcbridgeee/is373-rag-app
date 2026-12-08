"""The chat: the first screen after login. It answers with sources, follows up, and imports."""

from pathlib import Path

from app import care, database, security
from app.features import chat as chat_feature
from app.rag import answer as answering

ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "a long enough test passphrase"


def _account(client, username, admin=False, access=True):
    settings = client.app.state.settings
    security.signup(settings, username, PASSPHRASE)
    if admin:
        database.set_role(settings, username, "admin")
    elif access:
        care.change(settings, "test-admin", username, grant=True)


def _login(client, username):
    client.cookies.clear()
    token = client.get("/api/csrf").json()["csrf_token"]
    response = client.post(
        "/api/login",
        json={"username": username, "password": PASSPHRASE},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200
    return client.get("/api/csrf").json()["csrf_token"]


def _form_token(page):
    return page.text.split('name="csrf_token" value="')[1].split('"')[0]


def _fake_model(monkeypatch, seen=None):
    """Answer with the first retrieved passage, and remember what the model was sent."""
    monkeypatch.setenv("GROQ_API_KEY", "test-only")

    def call(question, hits, key, earlier=""):
        if seen is not None:
            seen.append({"question": question, "earlier": earlier})
        return f"She started sertraline [{hits[0].chunk.id}]. It helped her sleep [{hits[1].chunk.id}]."

    monkeypatch.setattr(answering, "_call_groq", call)


def test_home_sends_you_to_the_chat_or_to_login(client):
    client.cookies.clear()
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    _account(client, "therapist")
    _login(client, "therapist")
    assert client.get("/", follow_redirects=False).headers["location"] == "/chat"
    _account(client, "boss", admin=True)
    _login(client, "boss")
    assert client.get("/", follow_redirects=False).headers["location"] == "/admin"


def test_login_form_goes_to_chat_and_can_stay_signed_in(client):
    _account(client, "therapist")
    for remember, max_age in (("1", 14 * 24 * 60 * 60), ("", 15 * 60)):
        client.cookies.clear()
        page = client.get("/login")
        assert "Keep me signed in on this device" in page.text
        response = client.post(
            "/login",
            data={
                "username": "therapist",
                "password": PASSPHRASE,
                "csrf_token": _form_token(page),
                "remember": remember,
            },
            follow_redirects=False,
        )
        assert response.headers["location"] == "/"
        assert f"Max-Age={max_age}" in response.headers["set-cookie"]


def test_chat_needs_care_team_access(client):
    client.cookies.clear()
    assert client.get("/chat", follow_redirects=False).headers["location"] == "/login"
    _account(client, "newtherapist", access=False)
    token = _login(client, "newtherapist")
    assert client.get("/chat").status_code == 403
    api = client.post(
        "/api/chat", json={"message": "sleep?"}, headers={"X-CSRF-Token": token}
    )
    assert api.status_code == 403
    assert client.get("/api/passages/S01-C001").status_code == 403
    _account(client, "boss", admin=True)
    _login(client, "boss")
    assert client.get("/chat").status_code == 403


def test_login_opens_a_chat_that_asks_which_client(client):
    _account(client, "therapist")
    _login(client, "therapist")
    page = client.get("/chat")
    assert page.status_code == 200
    assert "Who are we talking about?" in page.text
    assert 'href="/clients/C01"' in page.text and "Jenny Alvarez" in page.text
    assert "name to start" in page.text
    assert 'rel="manifest"' in page.text
    # Nothing about a client is shown until one is picked.
    assert "Has she mentioned trouble sleeping?" not in page.text
    assert 'id="client-card"' not in page.text


def test_typing_a_name_opens_that_client(client):
    _account(client, "therapist")
    _login(client, "therapist")
    page = client.get("/chat")
    token = _form_token(page)
    found = client.post(
        "/chat",
        data={"message": "  jenny  alvarez ", "csrf_token": token},
        follow_redirects=False,
    )
    assert found.status_code == 303 and found.headers["location"] == "/clients/C01"
    # Two clients called Jenny: the list narrows to both instead of guessing.
    both = client.post("/chat", data={"message": "jenny", "csrf_token": token})
    assert both.status_code == 200
    assert "Jenny Alvarez" in both.text and "Jenny Rhodes" in both.text
    assert "Marcus Reed" not in both.text
    missing = client.post("/chat", data={"message": "Zelda", "csrf_token": token})
    assert missing.status_code == 422 and "No client named" in missing.text
    assert "No client matches" in client.get("/chat?q=zelda").text


def test_placeholder_clients_can_be_opened_but_not_asked_about(client):
    _account(client, "therapist")
    token = _login(client, "therapist")
    listed = client.get("/chat").text
    assert listed.index("Jenny Alvarez") < listed.index("Marcus Reed")
    page = client.get("/clients/C02?switched_from=C01")
    assert "No sessions with Marcus Reed yet." in page.text
    assert "Switched from Jenny Alvarez." in page.text
    assert 'id="transcript"' not in page.text and "disabled" in page.text
    refused = client.post(
        "/api/chat",
        json={"message": "How is he sleeping?", "client_id": "C02"},
        headers={"X-CSRF-Token": token},
    )
    assert refused.status_code == 409


def test_the_chat_shows_your_name(client):
    _account(client, "therapist")
    _login(client, "therapist")
    assert ">therapist</span>" in client.get("/clients/C01").text
    settings = client.get("/dashboard")
    assert "Your name in the chat" in settings.text
    saved = client.post(
        "/settings/name",
        data={"display_name": "  Dr.  Thorne ", "csrf_token": _form_token(settings)},
        follow_redirects=False,
    )
    assert saved.status_code == 303
    assert ">Dr. Thorne</span>" in client.get("/clients/C01").text


def test_a_client_space_shows_their_chats_sessions_and_card(client):
    _account(client, "therapist")
    _login(client, "therapist")
    page = client.get("/clients/C01")
    assert page.status_code == 200
    assert "Opened Jenny Alvarez" in page.text
    assert "Has she mentioned trouble sleeping?" in page.text
    assert 'placeholder="Ask about Jenny Alvarez"' in page.text
    assert 'name="client_id" value="C01"' in page.text
    assert "Chats about Jenny Alvarez will be listed here." in page.text
    # The client card lists every session with its note.
    assert "Session 6" in page.text and "Made up with Ashley" in page.text
    assert client.get("/clients/C99").status_code == 404


def test_switching_clients_says_who_you_left(client, monkeypatch):
    other = {**care.CLIENT, "id": "C02", "name": "Marcus Reed"}
    monkeypatch.setattr(care, "CLIENTS", (care.CLIENT, other))
    _account(client, "therapist")
    _login(client, "therapist")
    page = client.get("/clients/C02?switched_from=C01")
    assert "Switched from Jenny Alvarez." in page.text
    assert 'href="/clients/C01?switched_from=C02">Go back' in page.text
    # From inside Marcus's space, the list links back with where you came from.
    assert 'href="/clients/C01?switched_from=C02"' in page.text
    assert "Switched from" not in client.get("/clients/C01?switched_from=C01").text


def test_answer_has_citation_chips_and_sources(client, monkeypatch):
    _fake_model(monkeypatch)
    _account(client, "therapist")
    _login(client, "therapist")
    page = client.get("/clients/C01")
    sent = client.post(
        "/chat",
        data={
            "message": "What medication is she on?",
            "client_id": "C01",
            "csrf_token": _form_token(page),
        },
    )
    assert sent.status_code == 200 and "/chat/" in str(sent.url)
    assert 'class="c-cite"' in sent.text and "Sources (2)" in sent.text
    assert "What medication is she on?" in sent.text
    # The chat now appears in the past-chats list, titled by its first message.
    assert 'aria-current="page">What medication is she on?</a>' in sent.text


def test_follow_up_uses_the_earlier_question(client, monkeypatch):
    seen = []
    _fake_model(monkeypatch, seen)
    _account(client, "therapist")
    token = _login(client, "therapist")
    first = client.post(
        "/api/chat",
        json={"message": "What medication is she on?", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    queries = []
    retrieve = client.app.state.rag.retrieve

    def spy(query, **options):
        queries.append(query)
        return retrieve(query, **options)

    monkeypatch.setattr(client.app.state.rag, "retrieve", spy)
    second = client.post(
        "/api/chat",
        json={"message": "Did it help right away?", "chat_id": first["chat_id"]},
        headers={"X-CSRF-Token": token},
    ).json()
    assert second["chat_id"] == first["chat_id"]
    assert queries[0].startswith("What medication is she on?")
    assert "Therapist: What medication is she on?" in seen[1]["earlier"]
    # Earlier answers go in without their citation IDs, so they can't be cited again.
    assert "[S" not in seen[1]["earlier"]
    assert 'class="c-cite"' in second["html"]


def test_no_answer_shows_the_closest_passages(client, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-only")
    monkeypatch.setattr(
        answering, "_call_groq", lambda q, h, k, earlier="": answering.NOT_MENTIONED
    )
    _account(client, "therapist")
    token = _login(client, "therapist")
    reply = client.post(
        "/api/chat",
        json={"message": "What diagnosis does she have?", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    assert "Closest passages checked (3)" in reply["html"]
    assert reply["html"].count("data-passage=") == 3
    assert "Sources (" not in reply["html"]


def test_a_new_question_is_searched_on_its_own():
    assert chat_feature.is_follow_up("Did it help right away?")
    assert chat_feature.is_follow_up("And her sister?")
    assert chat_feature.is_follow_up("do they mention anything close?")
    assert not chat_feature.is_follow_up(
        "How has her relationship with her sister changed?"
    )


def test_earlier_turns_are_labeled_as_context_only():
    content = answering.user_content("Did it help?", [], "Therapist: What medication?")
    assert content.startswith(answering.EARLIER_RULE)
    assert content.endswith("Question: Did it help?")
    assert answering.user_content("Q?", []).startswith("Passages:")


def test_people_question_lists_people_without_a_search(client, monkeypatch):
    _account(client, "therapist")
    token = _login(client, "therapist")
    client.app.state.rag.edit_person("Ashley", "therapist", role="sister")
    monkeypatch.setattr(
        client.app.state.rag,
        "retrieve",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError),
    )
    reply = client.post(
        "/api/chat",
        json={"message": "Who has she talked about?", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    assert "Ashley" in reply["html"] and "sister" in reply["html"]


def test_chats_are_private_to_their_therapist(client, monkeypatch):
    _fake_model(monkeypatch)
    _account(client, "first")
    _account(client, "second")
    token = _login(client, "first")
    mine = client.post(
        "/api/chat",
        json={"message": "What medication is she on?", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    token = _login(client, "second")
    assert client.get(f"/chat/{mine['chat_id']}").status_code == 404
    other = client.post(
        "/api/chat",
        json={"message": "and then?", "chat_id": mine["chat_id"]},
        headers={"X-CSRF-Token": token},
    )
    assert other.status_code == 404
    assert (
        "Chats about Jenny Alvarez will be listed here."
        in client.get("/clients/C01").text
    )


def test_api_chat_needs_csrf_and_a_real_message(client):
    _account(client, "therapist")
    token = _login(client, "therapist")
    assert client.post("/api/chat", json={"message": "sleep?"}).status_code == 403
    short = client.post(
        "/api/chat",
        json={"message": "x", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    )
    assert short.status_code == 422
    # A new chat has to say which client it is about.
    nobody = client.post(
        "/api/chat", json={"message": "sleep?"}, headers={"X-CSRF-Token": token}
    )
    assert nobody.status_code == 422


def test_source_panel_gets_the_passage_and_its_neighbours(client):
    _account(client, "therapist")
    _login(client, "therapist")
    data = client.get("/api/passages/S03-C005").json()
    assert data["focus"] == "S03-C005" and data["session"]["session_number"] == 3
    assert [p["id"] for p in data["passages"]] == ["S03-C004", "S03-C005", "S03-C006"]
    assert data["url"] == "/sessions/S03#S03-C005"
    assert client.get("/api/passages/S03-C999").status_code == 404
    assert client.get("/api/passages/not-an-id").status_code == 404


def test_dropping_a_transcript_into_the_chat_imports_it(client):
    _account(client, "therapist")
    token = _login(client, "therapist")
    original = (ROOT / "corpus" / "S06.md").read_bytes()
    reply = client.post(
        "/api/chat/upload",
        files={
            "transcript": (
                "S07.md",
                original.replace(b"id: S06", b"id: S07"),
                "text/markdown",
            )
        },
        data={"chat_id": "", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    assert "Added session 7" in reply["html"]
    assert client.get("/sessions/S07").status_code == 200
    bad = client.post(
        "/api/chat/upload",
        files={"transcript": ("notes.txt", b"hi", "text/plain")},
        data={"chat_id": str(reply["chat_id"]), "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    assert "add notes.txt" in bad["html"] and bad["chat_id"] == reply["chat_id"]


def test_a_chat_can_be_deleted(client, monkeypatch):
    _fake_model(monkeypatch)
    _account(client, "therapist")
    token = _login(client, "therapist")
    made = client.post(
        "/api/chat",
        json={"message": "What medication is she on?", "client_id": "C01"},
        headers={"X-CSRF-Token": token},
    ).json()
    page = client.get(made["url"])
    gone = client.post(
        f"/chat/{made['chat_id']}/delete", data={"csrf_token": _form_token(page)}
    )
    assert gone.status_code == 200 and str(gone.url).endswith("/clients/C01")
    assert client.get(made["url"]).status_code == 404


def test_a_chat_can_be_pinned_to_the_top(client, monkeypatch):
    _fake_model(monkeypatch)
    _account(client, "therapist")
    token = _login(client, "therapist")
    made = [
        client.post(
            "/api/chat",
            json={"message": question, "client_id": "C01"},
            headers={"X-CSRF-Token": token},
        ).json()
        for question in ("What medication is she on?", "How is she sleeping?")
    ]
    page = client.get(made[0]["url"])
    assert ">Pin</button>" in page.text and "Pinned</p>" not in page.text
    pinned = client.post(
        f"/chat/{made[0]['chat_id']}/pin",
        data={"pinned": "1", "csrf_token": _form_token(page)},
    )
    assert ">Unpin</button>" in pinned.text
    # The pinned chat is listed first, under Pinned, though the other is newer.
    listed = pinned.text
    assert (
        listed.index("Pinned</p>")
        < listed.index("What medication is she on?</a>")
        < listed.index("How is she sleeping?</a>")
    )
    unpinned = client.post(
        f"/chat/{made[0]['chat_id']}/pin",
        data={"pinned": "0", "csrf_token": _form_token(pinned)},
    )
    assert "Pinned</p>" not in unpinned.text


def test_the_app_can_be_installed(client):
    manifest = client.get("/manifest.webmanifest")
    assert manifest.headers["content-type"].startswith("application/manifest+json")
    data = manifest.json()
    assert data["display"] == "standalone" and data["start_url"] == "/"
    for icon in data["icons"]:
        assert client.get(icon["src"]).status_code == 200


def test_enter_sends_and_the_box_is_ready_to_type(client):
    """The professor's demo: pressing Enter must send. chat.js does it; this checks the wiring.

    The keyboard behaviour itself (Enter sends, Shift+Enter adds a line, Enter
    while an input method is composing does nothing) is checked in a real
    browser, since CI runs no browser.
    """
    _account(client, "therapist")
    _login(client, "therapist")
    page = client.get("/clients/C01").text
    assert 'enterkeyhint="send"' in page and 'id="message"' in page
    assert '<script src="/static/chat.js' in page
    script = client.get("/static/chat.js").text
    assert 'event.key !== "Enter" || event.shiftKey || event.isComposing' in script
    assert "composer.requestSubmit()" in script
