"""The upkeep: it happens when it is due, survives being switched off, and only writes what is on record."""
from datetime import UTC, datetime, timedelta

import pytest

from background import life_calendar_job, narrative_arc_job, pattern_detection_job, unread_job, weekly_summary_job
from background.jobs import JOBS, is_due, run_job
from background.scheduler import run_due
from tests.app.conftest import NOON
from tests.app.test_tools import at


def test_every_job_runs_on_an_empty_nova_and_on_a_lived_in_one(nova, say, friends):
    for name in JOBS:
        assert isinstance(run_job(nova, name), dict)
    say("my sister Priya fought with me again", reading={"valence": -0.5, "primary_label": "anger", "arousal": 0.6},
        notes={"people": [{"name": "Priya", "relationship": "family", "note": "They fought"}],
               "moment": {"summary": "They fought with Priya", "topics": ["family"], "importance": 3}})
    for name in JOBS:
        assert isinstance(run_job(nova, name), dict)


def test_a_job_missed_while_off_is_due_at_once(nova):
    now = datetime.now(UTC)
    nova.jobs.record("integrity_check", now - timedelta(days=9), {})
    assert is_due(nova, "integrity_check", now)
    nova.jobs.record("integrity_check", now, {})
    assert not is_due(nova, "integrity_check", now + timedelta(hours=2))


def test_a_failed_weekly_job_does_not_lose_its_week(nova, monkeypatch):
    monkeypatch.setitem(JOBS, "goal_staleness", type(JOBS["goal_staleness"])(lambda app: 1 / 0, timedelta(days=7)))
    assert run_due(nova, ["goal_staleness"]) == []
    assert not is_due(nova, "goal_staleness")
    assert is_due(nova, "goal_staleness", datetime.now(UTC) + timedelta(hours=2))


def test_jobs_that_think_wait_for_quiet(nova):
    nova.messages.append("user", "hey", session_key="s", created_at=datetime.now(UTC))
    assert run_due(nova, ["narrative_arc", "integrity_check"]) == ["integrity_check"]


@pytest.fixture
def a_week(say, friends):
    say("got the internship at Razorpay!!", days=0, reading={"valence": 0.9, "arousal": 0.8, "primary_label": "joy"},
        notes={"moment": {"summary": "They got the internship at Razorpay", "topics": ["career"], "importance": 5},
               "life_event": {"title": "Got the internship at Razorpay", "kind": "career_transition"}})
    say("told my parents, amma cried", days=2, session="s2", reading={"valence": 0.6, "primary_label": "joy"},
        notes={"moment": {"summary": "They told their parents and their mother cried", "topics": ["family"], "importance": 4}})


def test_the_week_is_written_once_from_what_happened(a_week, nova, model, client, monkeypatch):
    model.journal = {"summary": "You got the internship, and told your parents.", "standout": "Amma cried."}
    at(monkeypatch, weekly_summary_job, NOON + timedelta(days=8))
    assert weekly_summary_job.run(nova)["written"]
    evidence = model.asked("journal")[-1][2]
    assert "They got the internship at Razorpay" in evidence and "2026-12" not in evidence
    assert not weekly_summary_job.run(nova)["written"]
    [week] = client.get("/longitudinal/summaries").json()
    assert week["week_narrative"] == "You got the internship, and told your parents."


def test_a_week_says_what_was_new_what_moved_and_how_it_compared(say, friends, nova, model, client, monkeypatch):
    client.post("/goals", json={"title": "Run 5k"})
    model.goal = {"about": "G1", "progress": "forward", "sure": 0.9}
    low, high = {"valence": -0.5, "primary_label": "sadness"}, {"valence": 0.6, "primary_label": "joy"}
    for n in range(3):
        say("work is grinding me down", days=n, session=f"a{n}", reading=low, notes={
            "moment": {"summary": f"Work ground them down {n}", "topics": ["work"], "importance": 3}})
    at(monkeypatch, weekly_summary_job, NOON + timedelta(days=8))
    model.journal = {"summary": "You had a grinding week."}
    weekly_summary_job.run(nova)
    for n in range(7, 10):
        say("finished the run 5k plan today", days=n, session=f"b{n}", reading=high, notes={
            "moment": {"summary": f"They went to pottery {n}", "topics": ["pottery"], "importance": 3}})
    at(monkeypatch, weekly_summary_job, NOON + timedelta(days=15))
    model.journal = {"summary": "You made a bowl.", "standout": "You laughed about the wonky bowl."}
    weekly_summary_job.run(nova)
    evidence = model.asked("journal")[-1][2]
    for line in ('They had never talked about "pottery" before', "They sounded lighter than the week before", "You had a grinding week.", "Run 5k"):
        assert line in evidence, line
    week = client.get("/longitudinal/summaries").json()[0]
    assert week["compared"] == "lighter" and week["new_topics"] == ["pottery"] and "wonky bowl" in week["standout"]
    assert week["goals_moved"] and "Run 5k" in week["goals_moved"][0]


def test_the_chapter_is_written_and_can_be_read(a_week, nova, model, client, monkeypatch):
    model.journal = {"title": "The internship", "summary": "It began when you got Razorpay.", "growth": ["Told their parents first"]}
    monkeypatch.setattr(nova.clock, "today", lambda moment=None: (NOON + timedelta(days=10)).date() if moment is None
                        else type(nova.clock).today(nova.clock, moment))
    narrative_arc_job.run(nova)
    chapters = client.get("/longitudinal/chapters").json()
    assert chapters[-1]["title"] == "The internship" and chapters[-1]["is_current"]
    assert [m["title"] for m in chapters[-1]["moments"]][:1] == ["They got the internship at Razorpay"]


def test_an_anniversary_becomes_a_look_back(a_week, nova, model, client, monkeypatch):
    model.journal = {"headline": "A year since Razorpay", "narrative": "A year ago you got the internship.", "questions": []}
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=1))
    life_calendar_job.run(nova)
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=366))
    assert life_calendar_job.run(nova)["retrospectives"] >= 1
    assert client.get("/longitudinal/lookbacks").json()
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=732))
    assert life_calendar_job.run(nova)["retrospectives"] == 1, "and the year after that"


def test_a_look_back_knows_both_ends(a_week, say, nova, model, monkeypatch):
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=1))
    life_calendar_job.run(nova)
    say("we shipped the thing at last", days=364, session="y", notes={
        "moment": {"summary": "They shipped their first big project", "topics": ["work"], "importance": 4}})
    model.journal = {"headline": "A year", "narrative": "You, then and now."}
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=366))
    life_calendar_job.run(nova)
    evidence = next(p for _, _, p in model.asked("journal") if "Look back" in p)
    assert "Then, 21 December: They got the internship at Razorpay" in evidence
    assert "Now, 20 December: They shipped their first big project" in evidence


def test_what_keeps_coming_round_is_noticed_and_shown(friends, say, nova, client, monkeypatch):
    for n in range(8):
        for day, mood in ((0, -0.6), (3, 0.5)):              # Mondays and Thursdays
            say("one more week of this", days=7 * n + day, session=f"s{n}{day}", reading={"valence": mood}, notes={
                "moment": {"summary": f"Something about pottery {n}{day}", "topics": ["pottery" if day else "work"], "importance": 2}})
    at(monkeypatch, pattern_detection_job, NOON + timedelta(days=60))
    assert pattern_detection_job.run(nova)["new_patterns"] == 3
    assert pattern_detection_job.run(nova)["new_patterns"] == 0
    noticed = client.get("/knowledge").json()["noticed"]
    assert set(noticed) == {"Mondays tend to be harder for them than other days.", "Work keeps weighing on them.",
                            "They light up when they talk about pottery."}


def test_the_day_after_is_not_an_anniversary(nova, say, friends, client, monkeypatch):
    say("we lost dadi last night", notes={"life_event": {"title": "Lost dadi", "kind": "major_loss"}})
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=3))
    life_calendar_job.run(nova)
    assert nova.longitudinal.look_backs() == [], "a look back at three days ago, headed 0 years since"
    assert not [i for i in nova.queue.load() if "since" in i.content_basis]
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=366))
    life_calendar_job.run(nova)
    assert nova.longitudinal.look_backs() == [], "nothing is written down from then, so there is nothing to look back at"
    assert [i.content_basis for i in nova.queue.load() if "since" in i.content_basis] == ["1 year since: Lost dadi"]


def test_what_was_missed_is_read_later_as_it_was_then(nova, say, model, monkeypatch):
    def stops(system, history, prompt):
        if "memory notes" in system:
            raise ConnectionError("the model stopped")
        return reads(system, history, prompt)

    reads = nova.read_json
    monkeypatch.setattr(nova, "read_json", stops)
    say("we lost dadi last night", reading={"valence": -0.8, "primary_label": "sadness", "arousal": 0.4})
    monkeypatch.setattr(nova, "read_json", reads)
    assert nova.memories.active_episodic(nova.default_user_id) == []
    say("lunch was ok", days=3, session="s2")
    at(monkeypatch, unread_job, NOON + timedelta(days=3, hours=1))
    model.notes = {"moment": {"summary": "Dadi died last night", "topics": ["dadi"], "importance": 5}}
    assert unread_job.run(nova) == {"read": 1}
    kept = nova.memories.active_episodic(nova.default_user_id)[0]
    assert kept.summary == "Dadi died on 20 December 2026" and kept.emotion_vector.dominant_label == "sadness"
    _, _, prompt = model.asked("notes")[-1]
    assert "Today is Monday 2026-12-21" in prompt and "lunch was ok" not in prompt
    assert unread_job.run(nova) == {"read": 0}


def test_the_page_shows_when_each_last_ran(client):
    assert client.post("/admin/jobs/integrity_check").json()["result"]["status"] == "INTACT"
    ran = {j["job"]: j["last_run"] for j in client.get("/admin/jobs").json()}
    assert ran["integrity_check"] and ran["narrative_arc"] is None
    assert client.post("/admin/jobs/nope").status_code == 404


def test_an_entry_in_their_voice_is_not_hers(friends, a_week, nova, model, monkeypatch):
    model.journal = {"summary": "I got the internship, and my parents cried."}
    at(monkeypatch, weekly_summary_job, NOON + timedelta(days=8))
    weekly_summary_job.run(nova)
    assert nova.longitudinal.latest(period="weekly").week_narrative.startswith("We talked on 2 days")
    system, history, _ = model.asked("journal")[-1]
    assert "uncle Ravi died" in history[-1]["content"], "she has seen how an entry reads"
