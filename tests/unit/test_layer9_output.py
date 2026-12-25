"""Layer 9: how a finished reply looks, paces and sounds."""
import random

import pytest

from backend.layer9_output import (
    AudioResult,
    UserFormatProfile,
    classify_format_feedback,
    format_reply,
    generate_ssml,
    synthesize,
    update_format_profile,
    word_delays,
)

PLAIN = UserFormatProfile()


@pytest.mark.parametrize("mode", ["casual", "technical_discussion", "crisis"])
def test_code_is_never_touched(mode):
    code = "```python\nif x:\n    y = {'a':  1}  # → 🎉\n```"
    assert code in format_reply(f"Here:\n\n{code}\n\nDone.", mode, PLAIN)
    assert format_reply("Run `a  b` now", mode, PLAIN) == "Run `a  b` now"


def test_conversation_is_prose():
    assert format_reply("## Plan\n- **Rest** first\n- Then eat", "casual", PLAIN) == "Plan\nRest first\nThen eat"


def test_technical_answers_keep_their_lists():
    text = "Two ways:\n1. **Token bucket**\n2. Sliding window"
    assert format_reply(text, "technical_discussion", PLAIN) == text
    assert "**" not in format_reply(text, "technical_discussion", UserFormatProfile(wants_plain=True))


def test_symbols_are_not_emoji():
    assert format_reply("A → B, done ✓, 5 ≥ 3", "casual", PLAIN) == "A → B, done ✓, 5 ≥ 3"


def test_emoji_only_for_people_who_use_them_and_never_in_a_hard_moment():
    uses = UserFormatProfile(emoji_usage_rate=0.5)
    assert format_reply("Yes! 🎉🎉 Go 🚀", "celebration", uses) == "Yes! 🎉 Go"
    assert format_reply("Yes! 🎉", "celebration", PLAIN) == "Yes!"
    assert format_reply("I'm sorry 💔", "emotional_support", uses) == "I'm sorry"


def test_a_reply_that_is_only_emoji_survives():
    assert format_reply("🎉", "casual", PLAIN) == "🎉"


@pytest.mark.parametrize("message, asked", [
    ("keep it short please", "short"), ("can you be more concise", "short"), ("your replies are too long", "short"),
    ("give me bullet points", "bullets"), ("stop using bullet points", "no_markdown"),
    ("your answers are too short", "long"), ("please explain in more detail", None),
    ("I made a shopping list", None), ("can you explain it", None), ("I can't do this any longer", None),
    ("tell me more", None), ("briefly, I quit", None), ("the plain truth is I'm tired", None),
    ("the meeting was too long", None)])
def test_only_remarks_about_the_replies_count(message, asked):
    assert classify_format_feedback(message) == asked


def test_habits_move_slowly():
    profile = update_format_profile(UserFormatProfile(), "lol 😂")
    assert 0 < profile.emoji_usage_rate < 0.5 and profile.asked_length == ""


def test_pacing_pauses_at_sentences_and_never_drags():
    steady = random.Random(1)
    delays = word_delays(["Hi. ", "How ", "are ", "you?"], "casual", "afternoon", steady)
    assert delays[1] > 2 * delays[2] and delays[0] < 80
    assert sum(word_delays(["word "] * 1500, "casual", "afternoon", steady)) <= 9000


def test_speech_is_well_formed_and_reads_what_can_be_read():
    ssml = generate_ssml("Try **this** & that. See https://x.y/z\n```\ncode\n```", "casual")
    assert "&amp;" in ssml and "**" not in ssml and "http" not in ssml and "<break" in ssml
    assert "The code is on the screen" in ssml
    assert "First, rest." in generate_ssml("- rest\n- eat", "technical_discussion")


def test_a_dead_speech_service_is_a_result_not_an_exception():
    class Dead:
        def synthesize(self, *_, **__):
            raise ConnectionError
    assert synthesize("hi", Dead(), "casual") == AudioResult(ok=False, error="tts synthesis failed: ")
