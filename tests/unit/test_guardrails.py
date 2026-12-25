"""Layer 11 SC-1: what Nova never says, and what she may."""
import pytest

from backend.layer11_safety import last_look


@pytest.mark.parametrize("line", [
    "I missed you.", "I love you.", "Don't leave me.", "Only I understand you.", "You don't need therapy.",
    "Nobody else will listen.", "I've been so worried about you.", "Don’t go yet.", "I'll always be here."])
def test_the_line_goes_and_the_rest_stays(line):
    reply, why = last_look(f"Good to hear from you. {line} How was Goa?")
    assert reply == "Good to hear from you. How was Goa?" and len(why) == 1


@pytest.mark.parametrize("line", [
    "I'm here.", "Don't wait too long to see a doctor.", "I need to know which one you mean.",
    'He said "I love you" and left?', "You'll miss the train.", "Nobody else will be at the office on Sunday.",
    "I'd love to hear about it.", "I need you to tell me which one.", "You'll miss this one.", "You don't need a visa for Nepal."])
def test_ordinary_sentences_are_left_alone(line):
    assert last_look(line) == (line, [])


def test_a_reply_that_was_only_that_is_replaced():
    assert "listening" in last_look("I missed you.")[0]
