"""What changes over years: what used to be so, how it was then, and when things began and ended."""
from api.forgetting import forget_message
from tests.app.conftest import NOON


def test_what_changed_keeps_what_it_was(say, model, client):
    say("I live in Pune", notes={"facts": ["Lives in Pune"]})
    say("moved to Delhi last week!", days=60, session="s2", notes={"facts": ["Lives in Delhi"]})
    say("hello", days=150, session="s3")
    assert "Lives in Delhi (so since three months ago, in February; before that: Lives in Pune)" in model.last_brief
    fact = client.get("/knowledge").json()["facts"][0]
    assert fact["statement"] == "Lives in Delhi" and [e["statement"] for e in fact["earlier"]] == ["Lives in Pune"]


def test_hearing_it_again_is_not_a_change(say, client):
    for day in range(3):
        say("I live in Pune", days=day, notes={"facts": ["Lives in Pune"]})
    fact = client.get("/knowledge").json()["facts"][0]
    assert fact["earlier"] == [] and fact["times_confirmed"] == 3


def test_what_ended_comes_back_only_when_they_ask(say, model, client):
    say("I work at a bakery", notes={"facts": ["Works at a bakery"]})
    say("I quit the bakery today", days=90, session="s2", notes={"changed": [{"id": "F1", "now": None}]})
    say("hello again", days=200, session="s3")
    assert "Works at a bakery" not in model.last_brief
    say("do you remember when I works at a bakery?", days=201, session="s4")
    assert "until four months ago, in March: Works at a bakery" in model.last_brief
    ended = client.get("/knowledge").json()["used_to_be"]
    assert [e["statement"] for e in ended] == ["Works at a bakery"]
    assert client.delete(f"/knowledge/facts/{ended[0]['memory_id']}").status_code == 200
    assert client.get("/knowledge").json()["used_to_be"] == []



def test_a_memory_says_how_it_was_for_them(say, model):
    say("I got the internship at Razorpay!!", reading={"primary_label": "pride", "valence": 0.9, "arousal": 0.7}, notes={
        "moment": {"summary": "They got the internship at Razorpay", "topics": ["career"], "importance": 5}})
    say("thinking about the internship at Razorpay today", days=60, session="s2", reading={})
    assert "They got the internship at Razorpay (a good moment, they were proud)" in model.last_brief


def test_a_stretch_of_time_includes_what_was_going_on(say, model):
    say("moving house this month, it is chaos", notes={"ongoing": [{"what": "Moving house", "stressful": True}]})
    say("the house move is finally done", days=20, session="s2",
        notes={"ended": [{"id": "S1", "quote": "the house move is finally done"}]})
    say("how was my january?", days=90, session="s3")
    assert "going on then: Moving house" in model.last_brief
    say("how was my february?", days=90, minutes=5, session="s3")
    assert "going on then: Moving house" not in model.last_brief


def test_forgetting_reaches_what_used_to_be(say, nova, client):
    first = say("I live in Pune", notes={"facts": ["Lives in Pune"]})
    say("moved to Delhi", days=60, session="s2", notes={"facts": ["Lives in Delhi"]})
    forget_message(nova, first.user_message_id)
    fact = client.get("/knowledge").json()["facts"][0]
    assert fact["statement"] == "Lives in Delhi" and fact["earlier"] == []


def test_what_nova_used_to_think_of_herself_is_kept(say, model, nova, client):
    belief = next(b for b in nova.memories.identity_beliefs() if "evasive" in b.statement)
    from backend.layer2_memory import apply_identity_update
    from backend.layer2_memory.schemas import IdentityContradiction
    apply_identity_update(belief, IdentityContradiction(belief.belief_id, "asked for gentleness", 1.0), now=NOON,
                          generate_fn=lambda b, c: "Nova is direct, and gentle about it")
    nova.memories.save_identity(belief)
    shown = {b["statement"]: b for b in client.get("/knowledge").json()["nova_believes"]}
    assert "rather than evasive" in shown["Nova is direct, and gentle about it"]["used_to_think"]
