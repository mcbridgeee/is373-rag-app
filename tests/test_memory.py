"""Memory: therapists can check and correct who the client talks about."""

import json

from app import care, security
from app.rag import people

PASSPHRASE = "a long enough test passphrase"


def _learn(index):
    def fake_model(body):
        found = [{"name": "Ashley", "role": "sister"}] if "Ashley" in body else []
        if "Dr. Patel" in body:
            found.append({"name": "Dr. Patel", "role": "doctor"})
        return json.dumps({"people": found})

    people.fill(index, extract=fake_model)


def _therapist(client, name="therapist"):
    settings = client.app.state.settings
    security.signup(settings, name, PASSPHRASE)
    care.change(settings, "test-admin", name, grant=True)
    token = client.get("/api/csrf").json()["csrf_token"]
    client.post(
        "/api/login",
        json={"username": name, "password": PASSPHRASE},
        headers={"X-CSRF-Token": token},
    )
    page = client.get("/memory")
    return page, page.text.split('name="csrf_token" value="')[1].split('"')[0]


def test_edits_sit_on_top_of_what_was_learned(tmp_path):
    from app.rag.store import Index  # pylint: disable=import-outside-toplevel
    from pathlib import Path  # pylint: disable=import-outside-toplevel

    index = Index(tmp_path)
    index.import_directory(Path(__file__).resolve().parents[1] / "corpus")
    _learn(index)
    assert {p["name"]: p["source"] for p in index.people()} == {
        "Ashley": "learned",
        "Dr. Patel": "learned",
    }
    index.edit_person("Dr. Patel", "therapist", role="psychiatrist")
    index.edit_person("Ashley", "therapist", hidden=True)
    index.edit_person("Marcus", "therapist", role="boss")
    shown = {p["name"]: p for p in index.people()}
    assert set(shown) == {"Dr. Patel", "Marcus"}
    assert shown["Dr. Patel"]["role"] == "psychiatrist"
    assert shown["Dr. Patel"]["source"] == "edited"
    assert shown["Marcus"]["source"] == "added" and shown["Marcus"]["sessions"] == []
    assert people.expand("How is her sister?", index.people()) == "How is her sister?"
    # Re-learning (a session uploaded again) keeps the therapist's edits.
    _learn(index)
    assert "Ashley" not in {p["name"] for p in index.people()}
    index.edit_person("Ashley", "therapist", hidden=False)
    assert {p["name"]: p["role"] for p in index.people()}["Ashley"] == "sister"


def test_memory_page_edits_and_is_off_the_home_page(client):
    _learn(client.app.state.rag)
    page, token = _therapist(client)
    assert page.status_code == 200 and "Ashley" in page.text and "sister" in page.text
    home = client.get("/dashboard").text
    assert "People Jenny mentions" not in home and 'href="/memory"' in home

    response = client.post(
        "/memory",
        data={"csrf_token": token, "name": "Dr. Patel", "role": "Psychiatrist"},
    )
    assert response.status_code == 200 and "corrected by therapist" in response.text
    forgot = client.post(
        "/memory", data={"csrf_token": token, "name": "Ashley", "action": "forget"}
    )
    assert "Forgotten (1)" in forgot.text

    bad = client.post(
        "/memory", data={"csrf_token": token, "name": "Ashley", "role": "big sister"}
    )
    assert bad.status_code == 422 and "one word" in bad.text
    assert (
        client.post("/memory", data={"csrf_token": "wrong", "name": "X"}).status_code
        == 403
    )


def test_memory_needs_care_team_access(client):
    assert client.get("/memory", follow_redirects=False).status_code == 303
    settings = client.app.state.settings
    security.signup(settings, "outsider", PASSPHRASE)
    token = client.get("/api/csrf").json()["csrf_token"]
    client.post(
        "/api/login",
        json={"username": "outsider", "password": PASSPHRASE},
        headers={"X-CSRF-Token": token},
    )
    assert client.get("/memory").status_code == 403
