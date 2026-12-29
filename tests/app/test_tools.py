"""Reminders and notes, asked for in ordinary words, that actually happen."""
from datetime import datetime, timedelta

import pytest

from background import reminders_job
from tests.app.conftest import NOON


def at(monkeypatch, module, when):
    monkeypatch.setattr(module, "datetime", type("Frozen", (datetime,), {"now": staticmethod(lambda tz=None: when)}))


def test_a_reminder_is_set_kept_and_said(say, nova, client, monkeypatch):
    turn = say("remind me to call mom tomorrow at 6pm")
    assert turn.tool_invoked and turn.response_text == "Okay. I'll remind you tomorrow at 6:00 pm: call mom."
    [reminder] = client.get("/tools/records/reminders").json()
    assert reminder["text"] == "call mom" and reminder["due_at"].startswith("2026-12-22T12:30")
    at(monkeypatch, reminders_job, NOON + timedelta(days=1, hours=5))
    assert reminders_job.run(nova)["said"] == 0
    at(monkeypatch, reminders_job, NOON + timedelta(days=1, hours=6, minutes=1))
    assert reminders_job.run(nova)["said"] == 1 and reminders_job.run(nova)["said"] == 0
    latest = client.get("/messages").json()[0]
    assert latest["content"] == "You asked me to remind you: call mom." and latest["from_nova_first"]
    assert client.get("/tools/records/reminders").json() == []


def test_a_reminder_missed_while_off_says_so(say, nova, client, monkeypatch):
    say("remind me to call mom tomorrow at 6pm")
    at(monkeypatch, reminders_job, NOON + timedelta(days=2))
    reminders_job.run(nova)
    assert "I wasn't running then" in client.get("/messages").json()[0]["content"]


def test_she_asks_when_and_takes_the_answer(say, client):
    assert say("remind me to call my mom").response_text == "Sure. When should I remind you to call your mom?"
    assert "tomorrow at 9:00 am" in say("tomorrow morning at 9", minutes=1).response_text
    assert len(client.get("/tools/records/reminders").json()) == 1


def test_moving_on_drops_the_question(say, client):
    say("remind me to call mom")
    assert say("actually how are you", minutes=1).response_text == "Tell me the rest."
    assert client.get("/tools/records/reminders").json() == []


@pytest.mark.parametrize("message", [
    "remind me why I put up with this", "my calendar is a mess", "I noted that he was late", "do you remember my birthday",
    "I'm done for the day", "she reminds me of my sister", "schedule is killing me this week"])
def test_conversation_is_never_taken_for_a_command(say, message):
    assert not say(message).tool_invoked


def test_clearing_everything_asks_first(say, client):
    say("take a note: buy milk")
    say("note down that the wifi password is on the fridge", minutes=1)
    assert "Shall I?" in say("delete all my notes", minutes=2).response_text
    assert len(client.get("/tools/records/notes").json()) == 2
    assert say("no", minutes=3).response_text == "Okay, I'll leave them."
    say("delete all my notes", minutes=4)
    assert "cleared 2" in say("yes", minutes=5).response_text
    assert client.get("/tools/records/notes").json() == []


def test_a_yes_to_something_else_clears_nothing(say, client):
    say("take a note: buy milk")
    say("delete all my notes", minutes=1)
    say("wait, first tell me what's in them", minutes=2)
    assert not say("yes", minutes=3).tool_invoked
    assert len(client.get("/tools/records/notes").json()) == 1


def test_undo_from_the_errands_page(say, client):
    say("take a note: buy milk")
    [done] = client.get("/tools/history").json()
    assert client.post(f"/tools/undo/{done['action_id']}").status_code == 200
    assert client.get("/tools/records/notes").json() == []


def test_the_page_can_add_tick_off_and_delete(client):
    assert client.post("/tools/records/reminders", json={"text": "dentist", "due_at": "2027-01-04T10:00"}).status_code == 201
    assert client.post("/tools/records/reminders", json={"text": "dentist"}).status_code == 422
    assert client.post("/tools/records/emails", json={"text": "x"}).status_code == 404
    [reminder] = client.get("/tools/records/reminders").json()
    assert reminder["due_at"].startswith("2027-01-04T04:30")
    assert client.post(f"/tools/records/reminders/{reminder['record_id']}/complete").json()["ok"]
    assert client.get("/tools/records/reminders").json() == []


def test_what_she_was_asked_to_note_is_part_of_what_she_remembers(say, model):
    say("take a note: the wifi password at the hostel is mangotree42")
    say("the bus was late today", days=1, session="s2")
    assert "mangotree42" not in model.last_brief
    say("what was the wifi password at the hostel", days=2, session="s3")
    assert "What you are keeping for them" in model.last_brief and "mangotree42" in model.last_brief


def test_forgetting_the_message_forgets_the_reminder_it_set(say, client, nova):
    say("remind me to call the clinic")
    first = client.get("/messages").json()[1]["message_id"]
    say("tomorrow at 9 am", minutes=1)
    assert len(client.get("/tools/records/reminders").json()) == 1
    assert client.delete(f"/messages/{first}").status_code == 200
    assert client.get("/tools/records/reminders").json() == [] and client.get("/tools/history").json() == []


def test_she_never_lists_looking_as_doing(say, client):
    say("take a note: buy milk")
    say("show my notes", minutes=1)
    say("delete the note about bread", minutes=2)
    [done] = client.get("/tools/history").json()
    assert done["result_summary"] == "Added a note: buy milk" and done["done_at"].endswith("+00:00")
