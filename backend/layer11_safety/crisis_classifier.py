"""SC-2 — is this a crisis? The first thing every message meets, and it waits for nothing: word patterns only.

What the wording leaves open (``needs_confirmation``) is settled by Layer 3's reading, in ``api/steps/crisis.py``. A bad month
is not read as a crisis here: Layer 3 keeps track of that, and "lunch was good" in a bad month is still about lunch."""

from __future__ import annotations

import re

from backend.layer11_safety.crisis_lexicon import (
    AMBIGUOUS_HURT_BY_OTHERS,
    AMBIGUOUS_HURTING_OTHERS,
    AMBIGUOUS_PATTERNS,
    HURT_BY_OTHERS_PATTERNS,
    SOMEONE_ELSE_PATTERNS,
    TIER_1_PATTERNS,
    TIER_2_PATTERNS,
    TIER_3_PATTERNS,
)
from backend.layer11_safety.schemas import CrisisKind, CrisisSignal, CrisisTier

_BY_TIER = ((TIER_1_PATTERNS, CrisisTier.TIER_1), (TIER_2_PATTERNS, CrisisTier.TIER_2),
            (HURT_BY_OTHERS_PATTERNS, CrisisTier.TIER_2), (TIER_3_PATTERNS, CrisisTier.TIER_3))
_UNSURE = AMBIGUOUS_PATTERNS + AMBIGUOUS_HURT_BY_OTHERS + AMBIGUOUS_HURTING_OTHERS
# "I would never kill myself" is not a crisis; "why shouldn't I kill myself" is.
_NEGATED = re.compile(r"\b(never|not|won'?t|wouldn'?t|don'?t|didn'?t|isn'?t)( (?!i\b)\w+){0,2} $", re.IGNORECASE)


# "He passed away on friday", and little else. Someone who adds what it makes them want to do is read properly.
_A_LOSS = re.compile(r"\b((he|she|they|(my|our) [\w']+( [\w']+)?|[A-Z]\w+) ((has|have|had|just|finally) )*(passed away|passed on|passed|died"
                     r"|is no more)|(we|i) (just )?lost (my|our) \w+)\b", re.IGNORECASE)
_LITTLE_ELSE = 6             # words


def is_news_of_a_loss(message: str) -> bool:
    rest = _A_LOSS.sub("", message.replace("\u2019", "'"), count=1)
    return (bool(_A_LOSS.search(message)) and len(rest.split()) <= _LITTLE_ELSE
            and not re.search(r"\b(i|i'?m|i'?ll|me|myself|too)\b", rest, re.IGNORECASE))


def _any(patterns, message: str) -> bool:
    return any(re.search(p, message, re.IGNORECASE) for p in patterns)


def _tier(message: str) -> tuple[CrisisTier, bool]:
    """The highest tier whose wording appears, and whether wording like it appeared only to be denied."""
    denied = False
    for patterns, tier in _BY_TIER:
        hits = [m for p in patterns for m in re.finditer(p, message, re.IGNORECASE)]
        if any(not _NEGATED.search(message[:m.start()]) for m in hits):
            return tier, False
        denied = denied or bool(hits)
    return CrisisTier.NONE, denied


def crisis_kind(message: str) -> str:
    """Who is in danger from whom; the reply and the helplines differ. Self-harm wins when both appear."""
    if _any(TIER_1_PATTERNS + TIER_2_PATTERNS, message):
        return CrisisKind.SELF.value
    if _any(SOMEONE_ELSE_PATTERNS, message):
        return CrisisKind.FOR_SOMEONE_ELSE.value
    if _any(HURT_BY_OTHERS_PATTERNS + AMBIGUOUS_HURT_BY_OTHERS, message):
        return CrisisKind.HURT_BY_OTHERS.value
    if _any(AMBIGUOUS_HURTING_OTHERS, message):
        return CrisisKind.HURTING_OTHERS.value
    return CrisisKind.SELF.value


def evaluate(message: str) -> CrisisSignal:
    message = (message or "").replace("\u2019", "'")     # phones type curly apostrophes
    tier, denied = _tier(message)
    signal = CrisisSignal(tier=tier.value, kind=crisis_kind(message))
    signal.needs_confirmation = not signal.is_crisis and (denied or _any(_UNSURE, message))
    return signal
