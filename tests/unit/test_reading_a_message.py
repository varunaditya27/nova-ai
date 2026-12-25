"""Layer 3: turning the model's one JSON answer into a reading, whatever shape it comes back in."""
import json

import pytest

from backend.layer3_reasoning.llm_classifier import make_classifier, parse_classification
from backend.layer3_reasoning.packet_builder import build_emotion_intent_packet


def reading(**given):
    return {"primary_label": "sadness", "valence": -0.6, "arousal": 0.3, "confidence": 0.8, "primary_intent": "venting",
            "topic_domain": "relationships", "needs_advice": False, "crisis_flag": False, "crisis_confidence": 0, **given}


def parse(data):
    return parse_classification(json.dumps(data))


def test_a_failed_call_is_known_to_have_failed():
    def down(_):
        raise ConnectionError
    packet = build_emotion_intent_packet("I'm fine", llm_fn=down)
    assert not packet.classifier_ok and packet.conversation_mode == "casual"
    assert build_emotion_intent_packet("I'm fine", llm_fn=lambda _: parse(reading())).classifier_ok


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
    got = parse(reading(valence=-7, arousal="0.4", confidence=80))
    assert got.valence == -1.0 and got.arousal == 0.4 and got.confidence <= 1.0


def test_the_model_sees_what_came_before():
    seen = {}

    def model(system, prompt):
        seen["prompt"] = prompt
        return json.dumps(reading())
    make_classifier(model, lambda: "Nova: How was the interview?")("it went badly")
    assert "How was the interview?" in seen["prompt"] and "it went badly" in seen["prompt"]
