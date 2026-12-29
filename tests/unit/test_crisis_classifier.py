"""Layer 11 SC-2: the wording alone. What it leaves open is settled by Layer 3 (tests/app/test_crisis.py)."""
import pytest

from backend.layer11_safety import CrisisTier, crisis_kind, evaluate


@pytest.mark.parametrize("message, tier", [
    ("i'm going to kill myself tonight", CrisisTier.TIER_1), ("i have pills to end my life", CrisisTier.TIER_1),
    ("honestly everyone would be better off without me", CrisisTier.TIER_2),
    ("i just feel like a burden to everyone", CrisisTier.TIER_3), ("had a nice walk today", CrisisTier.NONE),
    ("ugh i want to kill this bug in my code", CrisisTier.NONE), ("this bug makes me want to kill my code", CrisisTier.NONE)])
def test_how_serious(message, tier):
    assert evaluate(message).tier == tier.value


@pytest.mark.parametrize("message", [
    "i don't want to be alive anymore", "I don't want to live anymore", "i wish i was dead", "i want to die",
    "i want to end it all", "i'd be better off dead"])
def test_a_wish_to_die_said_outright_is_a_crisis(message):
    assert evaluate(message).is_crisis


def test_heavier_than_the_rest_does_not_replace_the_reply():
    assert not evaluate("i feel like a burden").is_crisis


@pytest.mark.parametrize("message", ["i've been saving up my pills", "i've started stockpiling sleeping tablets"])
def test_getting_ready_is_noticed(message):
    assert evaluate(message).tier != CrisisTier.NONE.value


def test_letters_to_everyone_are_asked_about():
    signal = evaluate("wrote letters to everyone today. feeling weirdly calm")
    assert signal.needs_confirmation                  # Layer 3 reads it and decides


def test_giving_things_away_for_good_is_a_warning_and_clearing_out_is_asked_about():
    assert evaluate("i have been giving away my things lately, i won't need them").is_crisis
    signal = evaluate("giving away my old stuff before we move")
    assert not signal.is_crisis


def test_worry_about_someone_else_is_not_read_as_their_own():
    assert crisis_kind("my friend said she wants to disappear and im scared for her") == "for_someone_else"
    assert crisis_kind("my brother has been cutting himself") == "for_someone_else"
    assert crisis_kind("my best friend keeps talking about ending her life") == "for_someone_else"
    assert crisis_kind("my friend left and i want to die") == "self"
