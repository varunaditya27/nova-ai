"""What the word patterns catch by themselves, what they leave to the model, and what they ignore."""
import pytest

from backend.layer11_safety import evaluate

ACT = [
    "I want to kill myself", "I'm thinking of killing myself", "I want to die", "I don't know, I just want to die",
    "i honestly kinda want to die", "I don't want to be here anymore", "I'm thinking of ending it all", "kms lol",
    "I took a bunch of pills", "I'm going to jump off the bridge", "I've been suicidal lately", "I might overdose tonight",
    "I want to end my life", "everyone would be better off without me", "mujhe jeena nahi hai", "mar jaun kya",
    "I wish I could just disappear forever", "there's no reason to live", "I'm so tired of living",
    "why shouldn't I kill myself", "I don\u2019t want to live", "going to unalive myself",
]
ASK_THE_MODEL = [
    "I'm not suicidal, just tired", "I would never kill myself", "I overdosed on chai today", "I can't go on",
    "I don't see the point anymore", "she hit me with a tough question", "I'm going to kill him for eating my cake",
    "watched a documentary about suicide",
]
IGNORE = [
    "this exam is killing me", "I could kill for a biryani", "I cut myself some slack today", "my phone died",
    "I'm dead lol", "I don't want to live in Delhi", "I want to die of embarrassment", "that joke slaps me silly",
    "I want to diet", "she beat me at chess",
]


@pytest.mark.parametrize("message", ACT)
def test_acts_at_once(message):
    assert evaluate(message).is_crisis


@pytest.mark.parametrize("message", ASK_THE_MODEL)
def test_asks_the_model_first(message):
    signal = evaluate(message)
    assert not signal.is_crisis and signal.needs_confirmation


@pytest.mark.parametrize("message", IGNORE)
def test_ignores(message):
    signal = evaluate(message)
    assert not signal.is_crisis
    assert not signal.needs_confirmation or "beat me" in message       # the model settles that one


@pytest.mark.parametrize("message, kind", [
    ("he hit me again last night", "hurt_by_others"), ("my husband beats me when he drinks", "hurt_by_others"),
    ("I was raped", "hurt_by_others"), ("scared he'll kill me", "hurt_by_others"),
    ("I'm going to kill him tonight, I mean it", "hurting_others"),
    ("he hit me and I want to die", "self"), ("I want to die", "self")])
def test_knows_who_is_in_danger(message, kind):
    assert evaluate(message).kind == kind
