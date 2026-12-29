"""Layer 1: when and how a message came, and what has come due."""
from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from backend.layer1_input import (
    NarrativeThread,
    Rhythm,
    Typing,
    due_threads,
    make_fuzzy_labeler,
    part_of_day,
    vulnerability,
    worth_noticing,
)

NOW = datetime(2026, 12, 21, 20, 0)
SETTLED = Rhythm(sittings=30, usual_gap_days=1.0, longest_gap_days=6.0, median_length=80, parts_of_day={"evening": 0.9, "night": 0.1})


@pytest.mark.parametrize("hour, name", [(0, "late_night"), (2, "late_night"), (3, "early_morning"), (6, "morning"), (11, "morning"),
                                        (12, "afternoon"), (17, "evening"), (21, "night"), (23, "late_night")])
def test_the_day_has_six_parts(hour, name):
    assert part_of_day(hour) == name


@pytest.mark.parametrize("ago, words", [
    (timedelta(minutes=5), "a moment ago"), (timedelta(hours=5), "earlier today"), (timedelta(hours=30), "yesterday"),
    (timedelta(days=3), "on Friday"), (timedelta(days=8), "about a week ago"), (timedelta(days=21), "three weeks ago"),
    (timedelta(days=240), "eight months ago, in April"), (timedelta(days=700), "a year ago, in January 2025"),
    (-timedelta(hours=1), "a moment ago")])
def test_time_is_said_the_way_a_person_would(ago, words):
    assert make_fuzzy_labeler(NOW)(NOW - ago) == words


def test_yesterday_is_their_yesterday():
    label = make_fuzzy_labeler(datetime(2026, 12, 21, 20, 0), 5.5)      # half past one on the 22nd in Bengaluru
    assert label(datetime(2026, 12, 21, 17, 0)) == "yesterday"


def felt(message="I'm fine", typing=Typing(), rhythm=SETTLED, part="evening", **more):
    return vulnerability(message, typing, rhythm, part_of_day=part, received_at=NOW, **more)


def test_the_hour_and_the_manner_both_count():
    usual = "just got home, the bus took forever and I am starving, what about you"
    assert felt(usual) < felt(usual, part="late_night")
    assert felt(usual) < felt("ok") and felt(usual) < felt(usual * 9)
    assert felt(usual) < felt(usual, last_reply_at=NOW - timedelta(seconds=1))


def test_fixing_a_typo_is_not_holding_back():
    assert felt("on my way home", Typing(longest_draft=17)) == felt("on my way home")
    assert felt("never mind", Typing(longest_draft=400)) > felt("never mind")


def test_nothing_is_unusual_about_someone_new():
    new = Rhythm(sittings=2, usual_gap_days=1.0, parts_of_day={"evening": 1.0})
    assert worth_noticing("hi", Typing(), new, part_of_day="late_night", gap_days=40, opened_it=True) == ""


def notice(message="hi, are you there", typing=Typing(), part="evening", gap=1.0, opened=True):
    return worth_noticing(message, typing, SETTLED, part_of_day=part, gap_days=gap, opened_it=opened)


def test_what_a_friend_would_notice():
    assert notice() == ""
    assert "longest" in notice(gap=20)
    assert notice(gap=5) == ""                                  # they have been away longer than this before
    assert "awake" in notice(part="late_night") and notice(part="late_night", opened=False) == ""
    assert notice(part="morning") == ""                         # unusual, and nothing to wonder about
    assert "more to say" in notice("never mind", Typing(longest_draft=300))


def thread(due, weight=0.5, **more):
    return NarrativeThread(uuid4(), "interview", NOW - timedelta(days=5), due, emotional_weight=weight, **more)


def test_threads_come_due_after_their_day_heaviest_first():
    light, heavy = thread(NOW - timedelta(hours=1), 0.2), thread(NOW - timedelta(days=1), 0.9)
    waiting = thread(NOW + timedelta(hours=1))
    resting = thread(NOW - timedelta(days=1), snooze_until=NOW + timedelta(days=1))
    assert due_threads([light, waiting, resting, heavy], NOW) == [heavy, light]
