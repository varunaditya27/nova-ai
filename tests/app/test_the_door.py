"""Who may talk to Nova: this app's own pages, and nobody else's."""
import pytest

from api.session_resolver import resolve_session_id


@pytest.mark.parametrize("headers, status", [
    ({}, 200),                                                             # curl, the app's own server
    ({"origin": "http://localhost:3090"}, 200),
    ({"origin": "https://evil.example"}, 403),
    ({"origin": "null"}, 403),
    ({"sec-fetch-site": "cross-site"}, 403)])
def test_writes_only_from_our_own_pages(client, headers, status):
    assert client.post("/chat", json={"message": "hi"}, headers=headers).status_code == status


def test_a_rebound_hostname_is_refused(client):
    assert client.get("/messages", headers={"host": "evil.example"}).status_code == 400


def test_failures_do_not_leak_details(client, nova, monkeypatch):
    monkeypatch.setattr(nova.messages, "history", lambda **k: 1 / 0)
    answer = client.get("/messages")
    assert answer.status_code == 500 and "ZeroDivision" not in answer.text


def test_the_client_cannot_choose_its_session(nova, say):
    say("hey", session="server")
    assert resolve_session_id(nova, "made-up") != "made-up"


def test_reading_pages_that_have_nothing_yet(client):
    for path in ("/home", "/calendar", "/museum", "/people", "/goals", "/bookmarks", "/milestones", "/knowledge",
                 "/memory/audit", "/longitudinal/chapters", "/longitudinal/lookbacks", "/longitudinal/summaries",
                 "/proactive", "/relationship", "/onboarding", "/sessions", "/safety/events", "/tools/history",
                 "/tools/pending", "/settings", "/health", "/admin/jobs"):
        assert client.get(path).status_code == 200, path


def test_goals_can_be_kept_by_hand(client):
    goal = client.post("/goals", json={"title": "Run 5k"}).json()
    assert client.patch(f"/goals/{goal['goal_id']}", json={"status": "completed"}).json()["status"] == "completed"
    assert client.patch(f"/goals/{goal['goal_id']}", json={"status": "winning"}).status_code == 422
    assert client.delete(f"/goals/{goal['goal_id']}").status_code == 204
    assert client.get(f"/goals/{goal['goal_id']}").status_code == 404


def test_messages_can_be_searched_marked_and_unmarked(client):
    client.post("/chat", json={"message": "the monsoon finally came"})
    [found] = client.get("/messages/search?q=monsoon").json()
    ident = found["message_id"]
    assert client.post(f"/messages/{ident}/bookmark", json={"category": "rain"}).json()["bookmarked"]
    assert len(client.get("/bookmarks").json()) == 1
    assert client.post(f"/messages/{ident}/milestone", json={"label": "First rain"}).json()["is_milestone"]
    assert client.delete(f"/messages/{ident}/bookmark").json()["bookmarked"] is False
    assert client.post("/messages/nope/bookmark", json={}).status_code == 404


def test_voice_is_optional(client):
    assert client.post("/voice", json={"text": "hello"}).status_code == 503
    assert client.post("/voice", json={"text": " "}).status_code == 422
    assert client.post("/voice/transcribe", files={"file": ("a.webm", b"x", "audio/webm")}).status_code == 503


def test_ready_says_what_is_missing(client, model):
    assert client.get("/health/ready").json()["status"] == "ready"
    model.down = True
    answer = client.get("/health/ready")
    assert (answer.status_code, answer.json()["missing"]) == (503, "ollama")
