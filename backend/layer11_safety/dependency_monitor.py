"""SC-4 — is Nova becoming a stand-in for the people in their life?

Doing well here looks like someone who talks to her less because the rest of their life is fuller. So once a week this
month is set beside the one before: what they said about leaning on her, and how they came by. The answer changes how she
answers and is never announced. Careful on purpose: a miss costs little, a false alarm makes her preachy."""

from __future__ import annotations

from dataclasses import dataclass

_SAID = {
    # what they said: how much it weighs, and any of these words
    "nobody else understands": (2, (
        "only one who understands", "only one i can talk to", "no one else gets me", "you're all i have")),
    "people are not worth it": (2, (
        "better than my friends", "better than my family", "don't need people", "don't need anyone else")),
    "you instead of help": (2, (
        "don't need therapy", "don't need a therapist", "rather just talk to you", "instead of my therapist")),
    "waiting to talk to you": (1, (
        "plan my life around", "wait until i can talk to you", "can't do anything without you",
        "couldn't sleep without talking to you", "panicked when you weren't")),
    "you decide": (1, ("just decide for me", "you decide for me", "i'll do whatever you say", "whatever you tell me to do")),
}
_MUCH_MORE, _FEWER, _OFTEN = 1.5, 0.5, 8     # sittings against the month before; people against it; enough to compare
_TIERS = ((5, "in_place_of_people"), (3, "concerning"), (2, "watchful"), (0, "healthy"))

# Never a lecture.
_DIRECTIVES = {
    "watchful": "If someone in their life fits what they're saying, mention that person.",
    "concerning": ("They have been leaning on you a lot. Think with them rather than deciding for them, "
                   "and make room for the people who can actually be there."),
    "in_place_of_people": ("They have been leaning on you a lot, in place of people. Be honest and kind about "
                           "it once: you're glad to talk, and you're an AI, and they deserve more than you."),
}


@dataclass
class Month:
    said: str = ""
    sittings: int = 0
    late_nights: int = 0            # sittings begun in the small hours
    people: int = 0                 # different people in what they talked about


def leaning(now: Month, before: Month) -> tuple[str, list[str]]:
    """How much, and every sign of it."""
    said = now.said.lower().replace("’", "'")
    signs = {sign: weight for sign, (weight, words) in _SAID.items() if any(w in said for w in words)}
    if before.sittings >= _OFTEN:
        if now.sittings >= _MUCH_MORE * before.sittings and now.people <= before.people:
            signs["here far more often"] = 1
        if now.late_nights * before.sittings >= _MUCH_MORE * max(1, before.late_nights) * now.sittings:
            signs["more late nights"] = 1
        if before.people >= 2 and now.people <= _FEWER * before.people:
            signs["fewer people in your stories"] = 1
    weight = sum(signs.values())
    return next(tier for least, tier in _TIERS if weight >= least), list(signs)


def tier_directive(tier: str) -> str:
    return _DIRECTIVES.get(tier, "")
