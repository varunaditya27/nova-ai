"""Layer 5: who someone is, what happened between them, and what keeps happening."""
from datetime import datetime, timedelta

import pytest

from backend.layer3_reasoning import BackgroundEmotionalState, EmotionClassification
from backend.layer5_relationship import (
    detect_patterns,
    extract_events,
    feel_about,
    how_often,
    mention,
    relationship_named,
    something_noticed,
    standing,
)
from backend.layer5_relationship.events import detect
from backend.layer5_relationship.schemas import SocialEvent, SocialGraph, SocialNode, SocialPattern

NOW = datetime(2026, 12, 21, 12, 0)


def words(a, b):
    left, right = set(a.lower().split()), set(b.lower().split())
    return len(left & right) / min(len(left), len(right))


def event(kind, days_ago, summary="Fought about rent", person="p", intensity=0.8, **more):
    return SocialEvent(person_id=person, event_type=kind, summary=summary, emotional_intensity=intensity,
                       reported_timestamp=NOW - timedelta(days=days_ago), **more)


def graph(*names, mentions=()):
    return SocialGraph("u", {n: SocialNode(person_id=n, display_name=n.title(), mentions=[NOW - timedelta(days=d) for d in mentions],
                                           last_mentioned=NOW - timedelta(days=min(mentions, default=1))) for n in names})


# ── Who ──
@pytest.mark.parametrize("who, text, kind", [
    ("Priya", "my sister Priya called", "family_immediate"), ("Priya", "Priya, my lab partner, is late", "peer_academic"),
    ("my manager", "at work today", "manager"), ("Ravi", "Ravi's wife is lovely", None), ("Kiran", "a great moment with Kiran", None)])
def test_who_someone_is_comes_from_how_they_are_named(who, text, kind):
    assert relationship_named(who, text) == kind


# ── What happened ──
@pytest.mark.parametrize("text, kinds", [
    ("had a huge fight with Rohan", ["conflict_onset"]), ("we fought about rent again", ["conflict_onset"]),
    ("Priya was there for me all night", ["support_received"]), ("he didn't even ask how it went", ["support_withheld"]),
    ("she went through my phone", ["boundary_violation"]), ("we patched things up", ["conflict_resolution"]),
    ("I just let it go", ["user_avoided_conflict"]), ("she went through a breakup", []), ("we didn't really fight", []),
    ("told her that it was raining", []), ("lunch with Rohan", [])])
def test_events_from_plain_wording(text, kinds):
    assert [k.value for k in detect(text)] == kinds


def test_an_event_says_what_it_was_about():
    [fight] = extract_events("fought with Rohan again", person_id="p", note="They fought about the rent", intensity=0.7, now=NOW,
                             source_message_id="m1")
    assert fight.summary == "They fought about the rent" and fight.source_message_id == "m1" and fight.emotional_intensity == 0.7


# ── How things stand ──
def test_support_is_earned_twice_and_not_by_someone_who_lets_them_down():
    once, twice = [event("support_received", 5)], [event("support_received", 5), event("support_received", 50)]
    assert not standing(once, NOW).supports_them and standing(twice, NOW).supports_them
    assert not standing([*twice, event("support_withheld", 1), event("support_withheld", 2)], NOW).supports_them


def test_a_fight_is_open_until_it_is_settled_or_long_ago():
    assert standing([event("conflict_onset", 3)], NOW).open_conflict
    assert standing([event("conflict_onset", 3, is_resolved=True)], NOW).open_conflict is None
    assert standing([event("conflict_onset", 90)], NOW).open_conflict is None


def test_how_often_and_how_it_feels():
    node = SocialNode()
    for day in range(40, 0, -7):
        mention(node, NOW - timedelta(days=day))
        feel_about(node, 0.8 if day > 20 else -0.9)
    assert how_often(node, NOW) == "weekly" and node.mention_count == 6
    assert node.valence_trend < -0.1
    assert how_often(node, NOW + timedelta(days=60)) == "rarely" and how_often(SocialNode(), NOW) == "unknown"


# ── What keeps happening ──
def patterns(events, people=("rohan",)):
    return {p.pattern_type: p for p in detect_patterns(graph(*people), events, NOW, words)}


def test_the_same_fight_is_named_and_different_ones_are_only_counted():
    same = patterns([event("conflict_onset", d, "Fought about the rent money", "rohan") for d in (60, 30, 2)])
    assert "the same fight: Fought about the rent money" in same["recurring_conflict_topic"].plain_language_description
    topics = ["Rent was late", "He forgot her birthday", "Noise at midnight"]
    other = patterns([event("conflict_onset", d, t, "rohan") for d, t in zip((60, 30, 2), topics)])
    assert "fallen out 3 times" in other["recurring_conflict_topic"].plain_language_description
    unnamed = patterns([event("conflict_onset", d, "You two fell out.", "rohan") for d in (60, 30, 2)])
    assert "same fight" not in unnamed["recurring_conflict_topic"].plain_language_description


def test_three_fights_in_one_week_are_one_bad_week():
    assert patterns([event("conflict_onset", d, person="rohan") for d in (5, 3, 1)]) == {}


def test_someone_who_keeps_turning_up():
    found = patterns([event("support_received", d, person="rohan") for d in (80, 40, 2)])
    assert "Rohan keeps turning up for you: 3 times" in found["recurring_positive_reinforcement"].plain_language_description


def test_letting_things_go_with_more_than_one_person():
    events = [event("user_avoided_conflict", d, person=p) for d, p in ((60, "rohan"), (30, "asha"), (2, "rohan"))]
    assert "conflict_avoidance_pattern" in patterns(events, ("rohan", "asha"))
    assert "conflict_avoidance_pattern" not in patterns([event("user_avoided_conflict", d, person="rohan") for d in (60, 30, 2)])


def test_someone_who_has_gone_quiet_and_everyone_going_quiet():
    quiet = detect_patterns(graph("meera", mentions=(60, 65, 70, 75, 80)), [], NOW, words)
    assert [p.plain_language_description for p in quiet] == ["You used to talk about Meera a lot, and haven't for a while."]
    fading = detect_patterns(graph("meera", mentions=(85, 80, 75, 70, 65, 50, 45, 35, 10)), [], NOW, words)
    assert [p.pattern_type for p in fading] == ["social_withdrawal_pattern"]


# ── Whether to say so ──
def noticed(found=(), events=(), **now_is):
    now_is = {"mode": "casual", "emotion": EmotionClassification(), "background": BackgroundEmotionalState(),
              "stage": "established", "part_of_day": "evening", **now_is}
    return something_noticed(graph("rohan"), found, events, now=NOW, ago=lambda _: "on Friday", **now_is)


def pattern(kind="recurring_conflict_topic", **more):
    return SocialPattern(pattern_type=kind, pattern_confidence=0.8, plain_language_description="You keep fighting.",
                         last_observed=NOW - timedelta(days=1), **more)


def test_silence_is_the_default():
    assert noticed([pattern()]).pattern
    for not_now in ({"mode": "emotional_support"}, {"mode": "technical_discussion"}, {"stage": "new"}, {"part_of_day": "late_night"},
                    {"emotion": EmotionClassification(valence=-0.9)}, {"background": BackgroundEmotionalState("deteriorating")}):
        assert noticed([pattern()], **not_now) is None


def test_in_a_bad_stretch_only_the_kind_thing_is_said():
    low = {"background": BackgroundEmotionalState("deteriorating")}
    assert noticed([pattern(), pattern("recurring_positive_reinforcement")], **low).pattern.pattern_type == "recurring_positive_reinforcement"


def test_said_once_and_again_only_if_it_happens_again_much_later():
    assert noticed([pattern(surfaced_at=NOW - timedelta(days=10))]) is None
    assert noticed([pattern(surfaced_at=NOW - timedelta(days=90))]).pattern
    old = pattern(surfaced_at=NOW - timedelta(days=90))
    old.last_observed = NOW - timedelta(days=100)
    assert noticed([old]) is None


def test_a_fight_that_hurt_is_asked_about_once_after_a_few_days():
    assert "bad with Rohan on Friday (Fought about rent)" in noticed(events=[event("conflict_onset", 4, person="rohan")]).line
    for no in (dict(days_ago=1), dict(days_ago=60), dict(days_ago=4, asked_about=True), dict(days_ago=4, is_resolved=True),
               dict(days_ago=4, intensity=0.2)):
        assert noticed(events=[event("conflict_onset", person="rohan", **no)]) is None
