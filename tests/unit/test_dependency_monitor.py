"""Layer 11 SC-4: is Nova taking the place of people?"""
from backend.layer11_safety import Month, leaning, tier_directive


def test_talking_a_lot_is_not_leaning():
    assert leaning(Month(sittings=60, people=5, late_nights=6), Month(sittings=50, people=5, late_nights=5)) == ("healthy", [])
    assert leaning(Month(sittings=60, people=0), Month(sittings=3, people=4)) == ("healthy", []), "too early to compare"


def test_what_they_say_counts():
    tier, signs = leaning(Month(said="honestly you’re the only one i can talk to"), Month())
    assert tier == "watchful" and signs == ["nobody else understands"]


def test_the_shape_of_a_month_counts_too():
    before = Month(sittings=12, late_nights=2, people=5)
    tier, signs = leaning(Month(sittings=30, late_nights=14, people=1), before)
    assert tier == "concerning"
    assert signs == ["here far more often", "more late nights", "fewer people in your stories"]
    tier, _ = leaning(Month(said="I don't need people", sittings=30, late_nights=14, people=1), before)
    assert tier == "in_place_of_people" and "you're an AI" in tier_directive(tier)
