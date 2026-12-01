"""Care-team access: therapists with access read and upload; admins manage access only."""

from pathlib import Path

from app import care, database, security

ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "a long enough test passphrase"


def _account(client, username, admin=False):
    settings = client.app.state.settings
    security.signup(settings, username, PASSPHRASE)
    if admin:
        database.set_role(settings, username, "admin")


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


def test_therapist_without_access_is_refused(client):
    _account(client, "newtherapist")
    token = _login(client, "newtherapist")
    for path in ("/ask", "/sessions", "/sessions/S01", "/upload"):
        page = client.get(path)
        assert page.status_code == 403 and "Ask an admin" in page.text
    api = client.post(
        "/api/ask", json={"question": "sleep?"}, headers={"X-CSRF-Token": token}
    )
    assert api.status_code == 403


def test_admin_manages_access_but_cannot_read(client):
    _account(client, "boss", admin=True)
    _account(client, "therapist")
    token = _login(client, "boss")
    for path in ("/ask", "/sessions/S02", "/upload"):
        page = client.get(path)
        assert page.status_code == 403 and "manage access but" in page.text
    api = client.post(
        "/api/ask", json={"question": "sleep?"}, headers={"X-CSRF-Token": token}
    )
    assert api.status_code == 403

    page = client.get("/admin")
    assert page.status_code == 200 and "No access" in page.text
    granted = client.post(
        "/admin/access",
        data={
            "username": "therapist",
            "action": "grant",
            "csrf_token": _form_token(page),
        },
    )
    assert "can now see" in granted.text and "granted therapist" in granted.text
    assert care.has_access(client.app.state.settings, "therapist")

    removed = client.post(
        "/admin/access",
        data={
            "username": "therapist",
            "action": "remove",
            "csrf_token": _form_token(granted),
        },
    )
    assert "can no longer see" in removed.text and "removed therapist" in removed.text
    assert not care.has_access(client.app.state.settings, "therapist")


def test_admin_accounts_can_never_be_given_access(client):
    _account(client, "boss", admin=True)
    _account(client, "boss2", admin=True)
    token = _login(client, "boss")
    response = client.post(
        "/api/admin/access",
        json={"username": "boss2", "action": "grant"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 422


def test_therapists_cannot_change_access(client):
    _account(client, "therapist")
    care.change(client.app.state.settings, "test", "therapist", grant=True)
    token = _login(client, "therapist")
    response = client.post(
        "/api/admin/access",
        json={"username": "therapist", "action": "remove"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 403
    assert care.has_access(client.app.state.settings, "therapist")


def _upload(client, name, content, token):
    return client.post(
        "/upload",
        data={"csrf_token": token},
        files={"transcript": (name, content, "text/markdown")},
    )


def test_upload_adds_replaces_and_ignores_repeats(client):
    _account(client, "therapist")
    care.change(client.app.state.settings, "test", "therapist", grant=True)
    _login(client, "therapist")
    page = client.get("/upload")
    original = (ROOT / "corpus" / "S06.md").read_bytes()

    same = _upload(client, "S06.md", original, _form_token(page))
    assert same.status_code == 200 and "Nothing changed" in same.text
    count = client.app.state.rag.chunk_count()

    shorter = original[: original.index(b"[00:02:30]")]
    replaced = _upload(client, "S06.md", shorter, _form_token(same))
    assert "Replaced S06" in replaced.text
    assert client.app.state.rag.chunk_count() < count

    added = _upload(
        client,
        "S07.md",
        original.replace(b"id: S06", b"id: S07"),
        _form_token(replaced),
    )
    assert "Added S07" in added.text
    assert client.get("/sessions/S07").status_code == 200


def test_upload_rejects_bad_files(client):
    _account(client, "therapist")
    care.change(client.app.state.settings, "test", "therapist", grant=True)
    _login(client, "therapist")
    token = _form_token(client.get("/upload"))
    assert "Markdown" in _upload(client, "notes.txt", b"hi", token).text
    assert "frontmatter" in _upload(client, "x.md", b"no frontmatter", token).text
    too_big = b"---\nid: S08\n---\n" + b"x" * 200_001
    assert "200 KB" in _upload(client, "big.md", too_big, token).text
    missing_csrf = _upload(client, "S06.md", b"x", "wrong")
    assert missing_csrf.status_code == 403


def test_logged_out_upload_goes_to_login(client):
    response = client.post(
        "/upload",
        files={"transcript": ("S06.md", b"x", "text/markdown")},
        follow_redirects=False,
    )
    assert response.status_code == 303 and response.headers["location"] == "/login"


def test_ask_history_is_private_to_the_therapist_who_asked(client):
    settings = client.app.state.settings
    for name in ("asker", "colleague"):
        _account(client, name)
        care.change(settings, "test-admin", name, grant=True)
    _login(client, "asker")
    page = client.get("/ask")
    answer = client.post(
        "/ask",
        data={"question": "sertraline", "method": "keyword", "csrf_token": _form_token(page)},
    )
    assert answer.status_code == 200 and "/ask/" in str(answer.url)
    saved = str(answer.url).split("/ask/")[1]
    reopened = client.get(f"/ask/{saved}?p=S03-C001")
    assert reopened.status_code == 200 and "sertraline" in reopened.text
    assert "In the transcript" in reopened.text or "in the transcript" in reopened.text
    _login(client, "colleague")
    assert client.get(f"/ask/{saved}").status_code == 404
    assert "sertraline" not in client.get("/ask").text


def _ask(client, question):
    page = client.get("/ask")
    response = client.post(
        "/ask",
        data={"question": question, "method": "keyword", "csrf_token": _form_token(page)},
    )
    return int(str(response.url).split("/ask/")[1]), _form_token(response)


def test_history_pin_delete_and_no_duplicates(client):
    settings = client.app.state.settings
    for name in ("asker", "colleague"):
        _account(client, name)
        care.change(settings, "test-admin", name, grant=True)
    _login(client, "asker")
    first, _ = _ask(client, "sertraline")
    other, token = _ask(client, "sister")
    client.post(f"/ask/{first}/pin", data={"csrf_token": token, "pinned": "1"})
    again, token = _ask(client, "sertraline")
    assert client.get(f"/ask/{first}").status_code == 404  # replaced, not duplicated
    page = client.get(f"/ask/{again}").text
    assert page.count(">sertraline</span>") == 1 and "Unpin" in page  # pin carried over

    _login(client, "colleague")
    token = _form_token(client.get("/ask"))
    blocked = client.post(f"/ask/{other}/delete", data={"csrf_token": token})
    assert blocked.status_code == 404

    _login(client, "asker")
    token = _form_token(client.get("/ask"))
    gone = client.post(f"/ask/{other}/delete", data={"csrf_token": token, "back": f"/ask/{other}"})
    assert gone.status_code == 200 and str(gone.url).endswith("/ask")
    assert client.get(f"/ask/{other}").status_code == 404


def test_sample_answer_is_public_and_read_only(client):
    client.cookies.clear()
    page = client.get("/demo")
    assert page.status_code == 200
    assert "Has the client talked about trouble sleeping?" in page.text
    assert 'class="passage card' in page.text and "<form" not in page.text.split("<main")[1]
    assert "See a sample answer" in client.get("/").text


def test_flagging_an_answer_is_saved_for_the_record(client):
    from app import history

    settings = client.app.state.settings
    _account(client, "asker")
    care.change(settings, "test-admin", "asker", grant=True)
    _login(client, "asker")
    ask_id, token = _ask(client, "sertraline")
    page = client.get(f"/ask/{ask_id}")
    assert "Copy with citations" in page.text and "Q: sertraline" in page.text
    bad = client.post(f"/ask/{ask_id}/flag", data={"csrf_token": token, "reason": "made-up"})
    assert bad.status_code == 422
    ok = client.post(
        f"/ask/{ask_id}/flag",
        data={"csrf_token": token, "reason": "wrong-citation", "note": "S03 is about meds"},
    )
    assert ok.status_code == 200 and "flag was saved" in ok.text
    [saved] = history.flags(settings)
    assert saved["reason"] == "wrong-citation" and saved["question"] == "sertraline"
    home = client.get("/dashboard").text
    assert "Your recent questions" in home and ">sertraline</a>" in home
