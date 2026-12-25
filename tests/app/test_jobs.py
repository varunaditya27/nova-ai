"""The upkeep: it happens when it is due, survives being switched off, and only writes what is on record."""
from datetime import UTC, datetime, timedelta

import pytest

from background import life_calendar_job, narrative_arc_job, weekly_summary_job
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
    model.journal = {"summary": "They got the internship, and told their parents.", "standout": "Amma cried."}
    at(monkeypatch, weekly_summary_job, NOON + timedelta(days=8))
    assert weekly_summary_job.run(nova)["written"]
    evidence = model.asked("journal")[-1][2]
    assert "They got the internship at Razorpay" in evidence and "2026-12" not in evidence
    assert not weekly_summary_job.run(nova)["written"]
    [week] = client.get("/longitudinal/summaries").json()
    assert week["week_narrative"] == "They got the internship, and told their parents."


def test_the_chapter_is_written_and_can_be_read(a_week, nova, model, client, monkeypatch):
    model.journal = {"title": "The internship", "summary": "It began with Razorpay.", "growth": ["Told their parents first"]}
    at(monkeypatch, narrative_arc_job, NOON + timedelta(days=10))
    narrative_arc_job.run(nova)
    chapters = client.get("/longitudinal/chapters").json()
    assert chapters[-1]["title"] == "The internship" and chapters[-1]["is_current"]


def test_an_anniversary_becomes_a_look_back(a_week, nova, model, client, monkeypatch):
    model.journal = {"headline": "A year since Razorpay", "narrative": "A year ago they got the internship.", "questions": []}
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=1))
    life_calendar_job.run(nova)
    at(monkeypatch, life_calendar_job, NOON + timedelta(days=366))
    assert life_calendar_job.run(nova)["retrospectives"] >= 1
    assert client.get("/longitudinal/lookbacks").json()


def test_the_page_shows_when_each_last_ran(client):
    assert client.post("/admin/jobs/integrity_check").json()["result"]["status"] == "INTACT"
    ran = {j["job"]: j["last_run"] for j in client.get("/admin/jobs").json()}
    assert ran["integrity_check"] and ran["narrative_arc"] is None
    assert client.post("/admin/jobs/nope").status_code == 404
