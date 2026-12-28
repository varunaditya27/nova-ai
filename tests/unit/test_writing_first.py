"""Layer 6: whether to write, about what, and in what tone."""
from datetime import datetime, timedelta

import pytest

from backend.layer1_input import NarrativeThread
from backend.layer6_proactivity import (
    on_long_silence,
    on_quiet_after_a_hard_talk,
    on_thread_due,
    priority,
    unanswered_backoff,
    why_not_now,
    why_not_this,
    write_first,
)
from backend.layer6_proactivity.message import instruction, problem_with
from backend.layer6_proactivity.schemas import ProactiveItem, ProactiveItemType, Timing

NOW = datetime(2026, 12, 21, 12, 0)
ABOUT = "Their interview at Razorpay on Wednesday"


def item(kind="thread_follow_up", **more):
    return ProactiveItem(item_type=kind, content_basis=ABOUT, earliest_send_time=NOW - timedelta(days=1),
                         expiry_time=NOW + timedelta(days=6), **more)


def test_nothing_stops_it_on_an_ordinary_afternoon():
    assert why_not_now(Timing(NOW)) == "" and why_not_this(item(), Timing(NOW)) == ""


@pytest.mark.parametrize("change, reason", [
    ({"enabled": False}, "turned_off"), ({"quiet_until": NOW + timedelta(days=1)}, "user_quiet_period"), ({"stage": "new"}, "relationship_too_new"),
    ({"part_of_day": "late_night"}, "late_night_block"), ({"usual_parts": {"evening": 1.0}}, "not_when_they_are_around"),
    ({"minutes_since_last_message": 2}, "active_session"), ({"sent_today": 1}, "daily_cap_reached"),
    ({"last_sent_at": NOW - timedelta(hours=5)}, "min_gap_not_met"), ({"after_crisis": True}, "post_crisis_sensitivity")])
def test_what_stops_any_message(change, reason):
    assert why_not_now(Timing(NOW, **change)) == reason


def test_what_stops_this_one():
    low, new = Timing(NOW, mood="deteriorating"), Timing(NOW, stage="acquaintance")
    assert why_not_this(item("goal_check_in"), low) == "not_in_a_bad_stretch" and why_not_this(item(), low) == ""
    assert why_not_this(item("goal_check_in"), new) == "too_early_for_this" and why_not_this(item(), new) == ""
    early, vague = item(), item()
    early.earliest_send_time, vague.content_basis = NOW + timedelta(days=1), " "
    assert why_not_this(early, Timing(NOW)) == "before_earliest_send_time" and why_not_this(vague, Timing(NOW)) == "nothing_good_to_say"


def test_every_kind_can_be_weighed_and_written():
    for kind in ProactiveItemType:
        assert priority(item(kind.value), Timing(NOW)) > 0 and ABOUT in instruction(item(kind.value), Timing(NOW))


def test_what_they_do_not_answer_sinks():
    ignored = Timing(NOW, answered={"thread_follow_up": (0, 4), "goal_check_in": (3, 3)})
    assert priority(item("goal_check_in"), ignored) > priority(item(), ignored)
    assert priority(item(), Timing(NOW)) > priority(item("goal_check_in"), Timing(NOW))


def test_the_gap_doubles_with_every_unanswered_message():
    assert [unanswered_backoff([False] * n + [True]) for n in range(3)] == [48, 96, 192] and unanswered_backoff([False] * 20) == 21 * 24


def thread(felt):
    from uuid import uuid4
    return NarrativeThread(uuid4(), ABOUT, NOW, NOW, felt=felt)


def test_a_dreaded_interview_is_not_asked_about_cheerfully():
    """How strongly they felt used to decide this, so terror read as excitement."""
    assert "don't sound cheerful" in instruction(on_thread_due(thread("anxiety"), NOW), Timing(NOW))
    assert "looking forward" in instruction(on_thread_due(thread("joy"), NOW), Timing(NOW))
    assert "Be soft" in instruction(item(), Timing(NOW, mood="mild_negative_drift"))
    assert "It has been weeks" in instruction(item(), Timing(NOW, minutes_since_last_message=30 * 1440))


@pytest.mark.parametrize("text, wrong", [
    ("So, Razorpay. How did it go?", ""), ("", "empty"), ("x" * 300, "long"), ("How was it? Good? Bad?", "question"),
    ("Just checking in!", "just checking in"), ("Hope it went well!", "assumed")])
def test_a_bad_message_is_caught(text, wrong):
    problem = problem_with(text, item())
    assert wrong in problem and bool(problem) == bool(wrong)


def test_one_second_chance_and_then_silence():
    said = iter(["Just checking in!", "So, Razorpay. How did it go?"])
    assert write_first(item(), Timing(NOW), lambda _: next(said)) == "So, Razorpay. How did it go?"
    assert write_first(item(), Timing(NOW), lambda _: "Just checking in!") is None


def test_silence_is_only_broken_when_it_is_long_for_them():
    left = NOW - timedelta(days=12)
    assert on_long_silence("The bakery and the broken oven", left, 1.0, NOW) and not on_long_silence("x", left, 6.0, NOW)
    assert on_long_silence("x", left, 1.0, NOW).item_id == on_long_silence("x", left, 1.0, NOW + timedelta(days=3)).item_id
    assert on_quiet_after_a_hard_talk("x", NOW - timedelta(days=4), -0.8, NOW) and not on_quiet_after_a_hard_talk("x", left, -0.2, NOW)


def test_only_something_heavy_is_named_as_unable_to_wait():
    from backend.layer6_proactivity import cannot_wait
    heavy, light = item(), item()
    heavy.content_basis, light.content_basis = "Mum's surgery on the 18th", "A chess match tonight"
    assert cannot_wait(heavy) and not cannot_wait(light)
