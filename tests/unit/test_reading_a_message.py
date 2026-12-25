"""Layer 3: from the model's one JSON answer to a mood, a kind of moment and a stance."""
import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from backend.layer3_reasoning.background_state import compute_background_state
from backend.layer3_reasoning.llm_classifier import make_classifier, parse_classification
from backend.layer3_reasoning.packet_builder import build_emotion_intent_packet
from backend.layer3_reasoning.posture import _BY_INTENT, _INSTRUCTIONS
from backend.layer3_reasoning.schemas import IntentLabel, ResponsePosture

NOW = datetime(2026, 12, 21, 20, 0)


def reading(**given):
    return {"primary_label": "neutral", "valence": 0.0, "arousal": 0.2, "primary_intent": "casual_chat", "topic_domain": "other",
            "needs_advice": False, "crisis_flag": False, "crisis_confidence": 0, **given}


def parse(data):
    return parse_classification(json.dumps(data))


def moods(*valences):
    return [SimpleNamespace(created_at=NOW - timedelta(days=len(valences) - i), emotion_vector=SimpleNamespace(valence=v))
            for i, v in enumerate(valences)]


def read(message="", *, now=NOW, moods=(), vulnerability=0.0, closeness=0.0, stressors=(), **given):
    return build_emotion_intent_packet(message, now=now, llm_fn=lambda _: parse(reading(**given)), moods=moods,
                                       vulnerability=vulnerability, closeness=closeness, active_stressors=stressors)


# ── The model's answer ──
def test_a_failed_call_is_known_to_have_failed():
    def down(_):
        raise ConnectionError
    packet = build_emotion_intent_packet("I'm fine", now=NOW, llm_fn=down)
    assert not packet.classifier_ok and packet.conversation_mode == "casual"
    assert read("I'm fine").classifier_ok


@pytest.mark.parametrize("message, intent", [
    ("what time is the exam?", "seeking_information"), ("can you help me plan my week", "seeking_advice"),
    ("I just need to vent", "venting"), ("btw turns out I got the flat", "providing_update"), ("hmm", "casual_chat")])
def test_without_the_model_a_few_plain_patterns_answer(message, intent):
    def down(_):
        raise ConnectionError
    assert build_emotion_intent_packet(message, now=NOW, llm_fn=down).intent.primary_intent == intent


@pytest.mark.parametrize("junk", [{}, {"primary_label": "???"}, {"primary_label": 3, "valence": "very"}])
def test_junk_is_not_a_reading(junk):
    with pytest.raises(ValueError):
        parse(junk)


def test_a_feeling_off_the_list_becomes_its_nearest_neighbour():
    assert parse(reading(primary_label="excitement", valence=0.8, arousal=0.7)).primary_label == "joy"
    assert parse(reading(primary_label="terror", valence=-0.55, arousal=0.75)).primary_label == "anxiety"


@pytest.mark.parametrize("flag, expected", [(True, True), ("true", True), ("false", False), (0, False), (None, False)])
def test_the_crisis_flag_means_what_it_says(flag, expected):
    assert parse(reading(crisis_flag=flag, crisis_confidence=0.9)).crisis_flag is expected


def test_numbers_are_kept_in_range():
    got = parse(reading(valence=-7, arousal="0.4"))
    assert got.valence == -1.0 and got.arousal == 0.4


def test_the_model_sees_what_came_before():
    seen = {}

    def model(system, prompt):
        seen["prompt"] = prompt
        return json.dumps(reading())
    make_classifier(model, lambda: "Nova: How was the interview?")("it went badly")
    assert "How was the interview?" in seen["prompt"] and "it went badly" in seen["prompt"]


# ── The kind of moment ──
@pytest.mark.parametrize("given, mode", [
    ({"crisis_flag": True, "crisis_confidence": 0.9, "primary_intent": "sharing_good_news"}, "crisis"),
    ({"valence": -0.6, "arousal": 0.1}, "emotional_support"),
    ({"valence": -0.6, "primary_intent": "seeking_information", "topic_domain": "academics"}, "emotional_support"),
    ({"primary_label": "joy", "valence": 0.8, "primary_intent": "sharing_good_news"}, "celebration"),
    ({"primary_intent": "seeking_information", "topic_domain": "academics"}, "technical_discussion"),
    ({"primary_intent": "goal_setting"}, "goal_planning"),
    ({"primary_intent": "seeking_advice", "topic_domain": "relationships"}, "social_coaching"),
    ({"primary_intent": "requesting_reflection"}, "life_review"), ({}, "casual")])
def test_the_kind_of_moment(given, mode):
    assert read(**given).conversation_mode == mode


@pytest.mark.parametrize("message, mistaken, meant", [
    ("explain token bucket vs sliding window", "sharing_good_news", "seeking_information"),
    ("when I think back to first year, I was someone else", "thinking_aloud", "requesting_reflection"),
    ("I want to learn Rust this winter, where do I start?", "seeking_information", "goal_setting"),
    ("I want to scream", "venting", "venting"), ("can you explain why he left me", "venting", "venting")])
def test_plain_wording_corrects_a_mislabel(message, mistaken, meant):
    assert read(message=message, primary_intent=mistaken).intent.primary_intent == meant


# ── The stance ──
def says(posture, packet):
    return packet.response_instruction.startswith(_INSTRUCTIONS[posture])


def test_every_intent_has_a_stance():
    assert set(_BY_INTENT) == {i.value for i in IntentLabel} and set(_INSTRUCTIONS) == set(ResponsePosture)


def test_venting_is_held_and_quiet_grief_is_given_room():
    assert says(ResponsePosture.VALIDATE_THEN_HOLD, read(primary_intent="venting", valence=-0.5, arousal=0.6))
    assert says(ResponsePosture.LISTEN_ONLY, read(primary_intent="venting", primary_label="sadness", valence=-0.8, arousal=0.1))


def test_asked_outright_for_help_nova_helps():
    packet = read("I feel awful, what should I do?", primary_intent="venting", primary_label="sadness", valence=-0.8, arousal=0.1)
    assert packet.intent.needs_advice and says(ResponsePosture.VALIDATE_THEN_SOLVE, packet)


def test_no_advice_means_no_advice():
    refused = read("please don't give me advice, what should I even do", needs_advice=True).intent
    assert refused.prefers_no_advice and not refused.needs_advice
    assert read("my manager was awful today", primary_intent="venting").intent.prefers_no_advice
    assert read("so much happened " * 60, primary_intent="seeking_validation").intent.prefers_no_advice


def test_in_a_bad_stretch_small_talk_may_be_a_break_from_it():
    low = moods(-0.7, -0.7, -0.6, -0.8)
    assert says(ResponsePosture.GENTLE_REDIRECT, read("seen any good films", moods=low))
    assert says(ResponsePosture.INFORM_WITH_WARMTH, read("seen any good films"))


# ── "I'm fine" ──
def test_fine_is_doubted_only_when_something_else_says_otherwise():
    assert "opening" not in read("I'm fine", valence=0.3, closeness=0.5).response_instruction
    assert "opening" in read("I'm fine", valence=0.1, vulnerability=0.55, closeness=0.5).response_instruction
    assert "opening" in read("it's nothing, all good", moods=moods(-0.7, -0.7, -0.6, -0.8), closeness=0.5).response_instruction
    assert "opening" not in read("I feel awful", valence=-0.8, vulnerability=0.55, closeness=0.5).response_instruction


def test_only_someone_close_says_it_out_loud():
    said = {c: read("I'm fine, all good", valence=0.4, vulnerability=0.6, closeness=c).response_instruction for c in (0.1, 0.5, 0.8)}
    assert "noticed" in said[0.8] and "opening" in said[0.5] and "opening" not in said[0.1] and "noticed" not in said[0.1]


def test_how_it_was_written_tempers_a_rosy_reading():
    assert read("great", primary_label="contentment", valence=0.5, vulnerability=0.9).primary_emotion.valence < 0.5
    assert read("great", valence=0.5, vulnerability=0.5).primary_emotion.valence == 0.5


# ── The last two weeks ──
@pytest.mark.parametrize("felt, label", [
    ((0.5, 0.4), "insufficient_data"), ((0.6, 0.6, 0.6, 0.6), "stable_positive"), ((0.0, 0.1, 0.0, 0.1, 0.0), "stable_neutral"),
    ((-0.7, -0.7, -0.7, -0.7), "significant_negative_drift"), ((-0.8, -0.5, -0.2, 0.1), "improving"),
    ((0.4, 0.2, 0.0, -0.2), "deteriorating")])
def test_how_the_last_two_weeks_have_been(felt, label):
    assert compute_background_state(moods(*felt), NOW).bes_label == label


def test_what_is_weighing_on_them_counts_and_wears_off():
    fresh = [SimpleNamespace(intensity=0.6, duration_days=5)] * 4
    old = [SimpleNamespace(intensity=0.6, duration_days=200)] * 4
    assert compute_background_state(moods(0.1, 0.1, 0.1), NOW, fresh).bes_label == "significant_negative_drift"
    assert compute_background_state(moods(0.1, 0.1, 0.1), NOW, old).bes_label == "stable_neutral"
