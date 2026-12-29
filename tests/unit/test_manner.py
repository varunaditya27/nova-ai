"""Layer 4: how well they know each other, and how this person likes to talk."""
import pytest

from backend.layer3_reasoning import BackgroundEmotionalState
from backend.layer4_persona import RelationshipState, how_they_talk, reply_length
from backend.layer4_persona.relationship import grow, stage_for_sessions
from backend.layer4_persona.style_learning import learn_communication_style


def after(*messages):
    state = RelationshipState()
    for message in messages:
        learn_communication_style(state, message)
    return state


@pytest.mark.parametrize("sittings, stage", [(0, "new"), (3, "new"), (4, "acquaintance"), (40, "developing"), (41, "established"),
                                             (100, "established"), (101, "close")])
def test_stages(sittings, stage):
    assert stage_for_sessions(sittings) == stage


def test_closeness_grows_fast_early_and_more_when_they_open_up():
    plain, open_ = RelationshipState(), RelationshipState()
    grow(plain, messages=5, strongest_feeling=0.2, opened_up=False)
    grow(open_, messages=5, strongest_feeling=0.8, opened_up=True)
    assert 0 < plain.tie_strength < open_.tie_strength and (plain.vulnerability_moments, open_.vulnerability_moments) == (0, 1)
    before = RelationshipState(tie_strength=0.9)
    grow(before, messages=5, strongest_feeling=0.2, opened_up=False)
    assert before.tie_strength - 0.9 < plain.tie_strength


def test_habits_move_slowly():
    assert how_they_talk(after("hey")) == ""
    assert "briefly" in how_they_talk(after(*["yeah gonna sleep"] * 8)) and "casually" in how_they_talk(after(*["yeah gonna sleep"] * 8))
    assert "at length" in how_they_talk(after(*["word " * 60] * 8))


@pytest.mark.parametrize("told", ["stop asking me questions", "Nova, please stop asking so many questions", "you ask too many questions"])
def test_told_to_ask_less_nova_asks_less_for_a_long_time(told):
    assert "fewer questions" in how_they_talk(after(told, *["what do you think?"] * 10))


def test_being_told_is_not_the_same_as_hearing_about_it():
    said = after("my mother won't stop asking me about marriage", "people keep giving me advice", "he told her to stop asking me questions")
    assert how_they_talk(said) == ""


def test_no_unasked_advice_once_told():
    assert "don't want advice" in how_they_talk(after("stop giving me advice"))
    assert "suggestion" in how_they_talk(after(*["any tips?"] * 6))


def test_what_is_plain_from_their_messages():
    said = ["the api keeps timing out lol", "my backend is on fire haha", "just tell me", "ok", "sleep now"]
    line = how_they_talk(RelationshipState(), said)
    assert "kid around" in line and "straight" in line and "real terms" in line
    assert how_they_talk(RelationshipState(), said[:3]) == ""


def test_length_follows_the_moment_the_hour_and_the_person():
    fine, low = BackgroundEmotionalState(), BackgroundEmotionalState("deteriorating")
    usual = reply_length("casual", "evening", fine, 0.5)
    assert reply_length("technical_discussion", "evening", fine, 0.5) > usual > reply_length("casual", "late_night", fine, 0.5)
    assert reply_length("casual", "evening", low, 0.5) < usual < reply_length("casual", "evening", fine, 0.8)
    assert reply_length("celebration", "late_night", low, 0.2) == 200
