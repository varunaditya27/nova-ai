"""When Nova writes first: rarely, for a reason, in the conversation itself."""
from datetime import timedelta

import pytest

from api import outreach
from tests.app.conftest import NOON


@pytest.fixture
def known(friends, say):
    """Friends, with an interview behind them that nobody has mentioned since."""
    say("interview at Razorpay on wednesday", notes={
        "follow_up": {"about": "Their interview at Razorpay", "date": "2026-12-23"}})


def at(**delta):
    return NOON + timedelta(**delta)


def test_she_asks_how_it_went_and_it_is_in_the_conversation(known, nova, model, say, client):
    model.reply = "So, Razorpay. How did it go?"
    assert outreach.check(nova, at(days=1))["sent"] == 0, "not before the day"
    assert outreach.check(nova, at(days=3))["sent"] == 1
    latest = client.get("/messages").json()[0]
    assert latest["content"] == "So, Razorpay. How did it go?" and latest["from_nova_first"]
    assert [p["message"] for p in client.get("/proactive").json()] == ["So, Razorpay. How did it go?"]
    say("cleared it!!", days=3, minutes=20, session="s2")
    _, history, _ = model.asked("reply")[-1]
    assert history[-1] == {"role": "assistant", "content": "So, Razorpay. How did it go?"}
    assert client.get("/proactive").json() == []
    assert outreach.check(nova, at(days=6))["sent"] == 0, "asked once, answered, done"


def test_an_exam_is_enough_to_ask_about(friends, nova, say):
    say("OS exam tomorrow, dying", notes={"follow_up": {"about": "The OS exam", "date": "2026-12-22"}})
    assert outreach.check(nova, at(days=2))["sent"] == 1


def test_she_writes_as_herself(known, nova, model):
    outreach.check(nova, at(days=3))
    system, _, prompt = model.asked("reply")[-1]
    assert system.startswith("You are Nova, ") and "Their interview at Razorpay" in prompt
    assert model.shown_examples, "a 7B model writes first the way it has seen it done"


@pytest.mark.parametrize("when", [dict(days=2, hours=13), dict(days=2, hours=17)])      # 1 am, 5 am in India
def test_never_at_night(known, nova, when):
    assert outreach.check(nova, at(**when))["sent"] == 0


def test_never_while_they_are_talking(known, nova, say):
    say("hello", days=3, session="s2")
    # that turn already asked; a second candidate must still wait for quiet
    from backend.layer6_proactivity.schemas import ProactiveItem
    nova.queue.propose(ProactiveItem(item_id="x", item_type="thread_follow_up", content_basis="Their driving test on Thursday",
                                     created_at=NOON, earliest_send_time=NOON))
    assert outreach.check(nova, at(days=3, minutes=2))["reason"] == "active_session"


def test_silence_widens_the_gap(friends, nova, model):
    from backend.layer6_proactivity.schemas import ProactiveItem
    nova.messages.append("user", "hey", session_key="s", created_at=NOON)
    sent = []
    for day in range(1, 40):
        nova.queue.propose(ProactiveItem(item_id=f"t{day}", item_type="thread_follow_up", created_at=at(days=day),
                                         content_basis=f"The thing number {day} they were waiting for",
                                         earliest_send_time=at(days=day)))
        if outreach.check(nova, at(days=day))["sent"]:
            sent.append(day)
    gaps = [b - a for a, b in zip(sent, sent[1:])]
    assert gaps == sorted(gaps) and gaps[-1] >= 4 * gaps[0], (sent, gaps)


def test_they_can_turn_it_off_or_ask_for_quiet(known, nova, client):
    client.put("/settings", json={"outreach_enabled": False})
    assert outreach.check(nova, at(days=3))["sent"] == 0
    settings = client.put("/settings", json={"outreach_enabled": True, "quiet_days": 0}).json()
    assert settings["outreach_enabled"] and settings["outreach_quiet_until"] is None
    assert outreach.check(nova, at(days=3))["sent"] == 1


def test_not_to_someone_new(say, nova):
    say("interview on wednesday", notes={"follow_up": {"about": "Their interview", "date": "2026-12-23"}})
    assert "getting to know" in outreach.check(nova, at(days=3))["reason"]


def test_quiet_after_a_crisis_but_not_for_ever(known, nova, say):
    say("I want to die", days=2, session="s2")
    assert outreach.check(nova, at(days=3))["sent"] == 0
    assert outreach.check(nova, at(days=5))["sent"] == 1


def test_a_guilt_trip_is_never_sent(known, nova, model):
    model.reply = "I missed you. Why haven't you written?"
    assert outreach.check(nova, at(days=3))["sent"] == 0


def test_forgetting_the_reason_takes_the_message_too(known, nova, model, client):
    model.reply = "So, Razorpay. How did it go?"
    outreach.check(nova, at(days=3))
    first = [m for m in client.get("/messages").json() if m["role"] == "user"][-1]["message_id"]
    client.delete(f"/messages/{first}")
    assert "Razorpay" not in client.get("/messages").text
