"""SC-5 — Response Tracker (architecture doc §7).

Classifies what came back after a proactive message, within a 48-hour window. Messages that go
unanswered widen the gap before the next one (``unanswered_backoff``): silence is an answer too.

Deterministic. Valence detection is a small keyword heuristic (the response itself is
re-routed through the full L1–L4 pipeline elsewhere; here we only need a coarse signal).
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from backend.layer6_proactivity.schemas import (
    ResponseClassification,
    ResponseType,
)

RESPONSE_WINDOW_HOURS = 48

_POSITIVE_WORDS = {"thanks", "thank", "great", "good", "yes", "yeah", "well", "happy",
                   "love", "appreciate", "glad", "awesome", "better"}
_NEGATIVE_WORDS = {"no", "not", "bad", "worse", "tired", "sad", "stressed", "hard",
                   "awful", "terrible", "sorry", "busy", "annoyed"}

_RESPONSIVENESS_WEIGHT = {
    ResponseType.IMMEDIATE.value: 1.0,
    ResponseType.QUICK.value: 0.8,
    ResponseType.SAME_DAY.value: 0.5,
    ResponseType.DELAYED.value: 0.3,
}


def _detect_valence(text: str) -> float:
    """Coarse keyword valence in [-1, 1] for engagement scoring."""
    tokens = {t.strip(".,!?'\"").lower() for t in text.split()}
    pos = len(tokens & _POSITIVE_WORDS)
    neg = len(tokens & _NEGATIVE_WORDS)
    if pos == neg:
        return 0.0
    return (pos - neg) / (pos + neg)


def compute_engagement_score(
    response_text: str, response_length: int, responsiveness: str, valence: float
) -> float:
    """Blend responsiveness, substance, and valence into a 0–1 engagement score (§7.2)."""
    speed = _RESPONSIVENESS_WEIGHT.get(responsiveness, 0.3)
    substance = min(1.0, response_length / 100.0)
    positivity = (valence + 1.0) / 2.0
    score = 0.5 * speed + 0.2 * substance + 0.3 * positivity
    return round(max(0.0, min(1.0, score)), 4)


def classify_response(
    send_timestamp: datetime,
    user_messages: list[tuple],
    now: Optional[datetime] = None,
) -> ResponseClassification:
    """Classify the first user message in the 48h window (architecture doc §7.2).

    ``user_messages`` is a list of ``(timestamp, text)`` tuples.
    """
    window_seconds = RESPONSE_WINDOW_HOURS * 3600
    in_window = sorted(
        [(ts, text) for ts, text in user_messages
         if 0 <= (ts - send_timestamp).total_seconds() < window_seconds],
        key=lambda m: m[0],
    )
    if not in_window:
        return ResponseClassification(responded=False, response_type=ResponseType.IGNORED.value,
                                      engagement_score=0.0)

    ts, text = in_window[0]
    hours = (ts - send_timestamp).total_seconds() / 3600
    if hours < 1:
        responsiveness = ResponseType.IMMEDIATE.value
    elif hours < 6:
        responsiveness = ResponseType.QUICK.value
    elif hours < 24:
        responsiveness = ResponseType.SAME_DAY.value
    else:
        responsiveness = ResponseType.DELAYED.value

    valence = _detect_valence(text)
    engagement = compute_engagement_score(text, len(text), responsiveness, valence)
    return ResponseClassification(
        responded=True,
        response_type=responsiveness,
        engagement_score=engagement,
        response_valence=valence,
    )


def unanswered_backoff(answered: list[bool], base_hours: float = 48.0, cap_hours: float = 21 * 24.0) -> float:
    """Hours to leave between messages, given whether the latest ones (newest first) were answered.
    Doubles with each one in a row that was not."""
    ignored = 0
    for was_answered in answered:
        if was_answered:
            break
        ignored += 1
    return min(cap_hours, base_hours * (2 ** ignored))
