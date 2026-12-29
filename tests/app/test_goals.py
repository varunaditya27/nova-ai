"""Goals, through real turns: heard, understood, kept up, and let go of only by them."""
from datetime import timedelta

import pytest

from backend.layer7_goals import OPEN
from background import goal_staleness_job
from tests.app.conftest import NOON
from tests.app.test_tools import at

STEPS = {"milestones": [{"title": "Run three kilometres", "target_date": None}, {"title": "Sign up for a race"}],
         "habits": [{"title": "Go for a run", "frequency": "daily", "target_count_per_period": 1}]}


@pytest.fixture
def running(friends, say, model):
    model.steps = STEPS
    model.goal = {"about": "new", "title": "Run a five kilometre race", "why": "To clear her head after work", "sure": 0.9,
                  "deadline": "2027-03-14", "deadline_words": "by March", "measure": "5 km"}
    say("I want to run a five kilometre race by march, it clears my head after work")
    model.goal = {"about": None}


def test_a_goal_is_heard_with_its_reason_and_always_known(running, say, model, client):
    [goal] = client.get("/goals").json()
    assert goal["title"] == "Run a five kilometre race" and goal["why"] == ["To clear her head after work"]
    assert goal["deadline"].startswith("2027-03-1") and goal["measure"] == "5 km" and len(goal["milestones"]) == 2
    say("the ovens broke today", days=1, session="s2")
    assert "Run a five kilometre race (by March). Why: To clear her head after work" in model.last_brief


def test_what_is_in_the_way_and_what_helps(running, say, model, client):
    model.goal = {"about": "G1", "progress": "setback", "in_the_way": "Her knee hurts in the cold", "sure": 0.9}
    say("skipped the five kilometre race, bad knee", days=2, session="s2")
    model.goal = {"about": "G1", "helps": "Running with Meera", "deadline": "2027-04-01", "deadline_words": "by April", "sure": 0.9}
    say("the five kilometre race moved to april, Meera helps", days=5, session="s3")
    [goal] = client.get("/goals").json()
    assert goal["in_the_way"] == ["Her knee hurts in the cold"] and goal["helps"] == ["Running with Meera"]
    assert goal["deadline_description"] == "by April"
    model.goal = {"about": None}
    say("skipped the five kilometre race run again", days=9, session="s4", reading={"valence": -0.2})
    assert "One setback, not a verdict. It has got in the way before: Her knee hurts in the cold" in model.last_brief
    assert "What has worked for them: Running with Meera" in model.last_brief


def test_a_habit_keeps_itself(running, say, client):
    say("I went for a run", days=2, session="s3")
    say("I went for a run again", days=3, session="s4")
    say("yes I went for a run", days=3, minutes=5, session="s4")
    [habit] = client.get("/goals").json()[0]["habits"]
    assert habit["current_streak"] == 2 and habit["total_check_ins"] == 2


def test_a_step_is_ticked_off_when_they_say_so(running, say, model, client):
    model.goal = {"about": "G1", "progress": "forward", "step": "S1", "sure": 0.9}
    say("made progress on the race, run three kilometres", days=1, session="s2")
    [goal] = client.get("/goals").json()
    assert [m["status"] for m in goal["milestones"]] == ["reached", "pending"] and goal["milestones"][0]["reached_at"]
    assert goal["status"] == "on_track" and goal["progress_score"] == 0.5
    say("the race run, three kilometres again", days=2, session="s3")
    assert client.get("/goals").json()[0]["progress_score"] < 0.6, "a step counts once"


def test_the_finish_remembers_the_start(running, say, model, client):
    model.goal = {"about": "G1", "progress": "done", "sure": 0.9}
    say("I finished the five kilometre race!!", days=80, session="s2", reading={"valence": 0.9, "primary_label": "joy"})
    assert "They first told you" in model.last_brief and "They wanted it because: To clear her head after work" in model.last_brief
    assert client.get("/goals").json() == [] and client.get("/goals", params={"status": "completed"}).json()


def test_done_for_the_day_finishes_nothing(running, say, client):
    say("finally finished it, that assignment", days=1, session="s2")
    assert client.get("/goals").json()[0]["status"] == "active"


def test_a_quiet_goal_rests_and_talk_of_it_wakes_it(running, say, nova, model, client, monkeypatch):
    for days, status in ((15, "at_risk"), (31, "paused")):
        at(monkeypatch, goal_staleness_job, NOON + timedelta(days=days))
        goal_staleness_job.run(nova)
        assert nova.goals.load_by_status([status])
    model.goal = {"about": "G1", "sure": 0.9}
    say("thinking about the five kilometre race again", days=40, session="s2")
    assert client.get("/goals").json()[0]["status"] == "active"


def test_a_vague_or_unsure_goal_is_not_kept(friends, say, model, client):
    for heard in ({"about": "new", "title": "Sleep", "sure": 0.3}, {"about": "new", "title": None, "sure": 0.9}, {"about": "G7"}, {}):
        model.goal = heard
        say("I want to sleep for a week")
    assert client.get("/goals").json() == []


def test_forgetting_why_leaves_the_goal(running, say, nova, model, client):
    from api.forgetting import forget_message
    model.goal = {"about": "G1", "in_the_way": "A secret about her knee", "sure": 0.9}
    turn = say("the five kilometre race, my knee, please never tell", days=1, session="s2")
    forget_message(nova, turn.user_message_id)
    [goal] = client.get("/goals").json()
    assert goal["in_the_way"] == [] and goal["why"] == ["To clear her head after work"]


def test_a_goal_that_went_quiet_is_set_aside_where_they_can_see_it(running, client, nova):
    [goal] = nova.goals.load_by_status(OPEN)
    goal.status = "paused"
    nova.goals.save(goal)
    assert client.get("/goals").json() == []
    assert [g["title"] for g in client.get("/goals?status=set_aside").json()] == [goal.title]


def test_the_end_of_a_step_is_not_congratulated_as_the_end_of_the_goal(running, say, model):
    say("I finished it, run three kilometres", days=1, session="s2")
    assert "They have done it" not in model.last_brief and 'progress on "Run a five kilometre race"' in model.last_brief
    say("I finished it, run a five kilometre race", days=2, session="s3")
    assert "They have done it" in model.last_brief and "clear her head" in model.last_brief


def test_a_goal_from_the_examples_is_not_theirs(friends, say, model, client):
    model.goal = {"about": "new", "title": "Write a novel", "sure": 0.9}
    say("I want to be better at mornings")
    assert client.get("/goals").json() == []
    say("I want to write that novel at last", minutes=2)
    assert [g["title"] for g in client.get("/goals").json()] == ["Write a novel"]
