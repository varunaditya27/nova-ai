"""The people in their life, through real turns: how things stand, and what Nova does with it."""
from datetime import timedelta

import pytest

from background import social_pattern_job
from tests.app.conftest import NOON

HURT = {"primary_label": "anger", "valence": -0.7, "arousal": 0.8, "primary_intent": "venting", "topic_domain": "relationships"}


def rohan(note):
    return {"people": [{"name": "Rohan", "relationship": "friend", "note": note}]}


@pytest.fixture
def person(client, monkeypatch, nova):
    def _person(name="Rohan"):
        listed = next(p for p in client.get("/people").json() if p["display_name"] == name)
        return client.get(f"/people/{listed['person_id']}").json()
    return _person


def test_a_fight_is_open_until_they_make_up(friends, say, person, model):
    say("had a big fight with Rohan", notes=rohan("They fought about the project"), reading=HURT)
    say("about Rohan", days=1, reading={})
    assert "they fell out yesterday and you haven't heard that it's settled" in model.last_brief
    say("Rohan and I talked it out", days=3, session="s2", notes=rohan("They made up"))
    say("Rohan sent a meme", days=4, session="s3")
    assert "they fell out" not in model.last_brief
    kinds = {e["event_type"]: e for e in person()["recent_events"]}
    assert kinds["conflict_onset"]["is_resolved"] and kinds["conflict_onset"]["summary"] == "They fought about the project"
    assert not person()["active_conflict"]


def test_she_asks_once_how_a_fight_turned_out(friends, say, model):
    for n in range(20):
        say("just the ovens", days=n / 24, session=f"early-{n}")
    say("had a big fight with Rohan", days=1, session="f", notes=rohan("They fought about the project"), reading=HURT)
    say("nice weather for once", days=5, session="later", reading={})
    assert "Things were bad with Rohan yesterday" not in model.last_brief
    assert "Things were bad with Rohan on" in model.last_brief and "They fought about the project" in model.last_brief
    say("and good chai", days=5, minutes=4, session="later")
    assert "Things were bad with Rohan" not in model.last_brief


def test_someone_who_is_there_for_them(friends, say, person, model):
    for day in (0, 30, 60):
        say("Rohan stayed up with me before the exam", days=day, session=f"s{day}", notes=rohan("Stayed up with them"))
    say("Rohan again", days=61, session="x")
    assert "has been there for them more than once" in model.last_brief
    assert person()["mention_count"] == 3 and person()["first_mentioned"].startswith("2026-12-21")


def test_a_pattern_is_found_said_once_and_kept(friends, say, nova, model, person, monkeypatch):
    for day in (0, 30, 60):
        say("fought with Rohan", days=day, session=f"s{day}", notes=rohan("They fought about the project"), reading=HURT)

    class Later:
        @staticmethod
        def now(_tz=None):
            return NOON + timedelta(days=90)
    monkeypatch.setattr(social_pattern_job, "datetime", Later)
    assert social_pattern_job.run(nova)["patterns"] == 1
    assert "keep coming back to the same fight" in person()["active_patterns"][0]["plain_language_description"]
    for n in range(20):
        say("just the ovens", days=91 + n / 24, session=f"late-{n}", reading={})
    said = sum("keep coming back to the same fight" in system + prompt for system, _, prompt in model.asked("reply"))
    assert said == 1
    assert social_pattern_job.run(nova)["patterns"] == 1, "found again, and still remembered as said"
    say("the ovens", days=95, session="after")
    assert "keep coming back to the same fight" not in model.last_brief


def test_a_stored_graph_from_an_older_version_loads(nova, client):
    import infra.db.models as m
    from infra.db.engine import session_scope
    with session_scope(nova.session_factory) as s:
        s.add(m.SocialGraph(user_id=nova.default_user_id, payload={
            "user_id": nova.default_user_id, "version": 3, "last_updated": None, "edges": {"a": {}},
            "nodes": {"p1": {"person_id": "p1", "display_name": "Asha", "conflict_count": 2, "data_source": "user_stated",
                             "mention_count": 4, "last_mentioned": "2026-01-01T00:00:00+00:00"}}}))
    [asha] = client.get("/people").json()
    assert asha["display_name"] == "Asha" and asha["interaction_frequency"] == "unknown"
