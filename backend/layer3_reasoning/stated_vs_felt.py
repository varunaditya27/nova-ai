"""When the words say "I'm fine" and nothing else does.

Never a diagnosis: the most it does is leave a small opening, or, once they know each other well, say so."""

from __future__ import annotations

from dataclasses import dataclass

from backend.layer3_reasoning.schemas import NEGATIVE_DRIFT, BackgroundEmotionalState, EmotionClassification, Opening

_BRUSHING_OFF = ("i'm fine", "i'm okay", "i'm good", "don't worry about it", "it's nothing", "all good",
                 "not a big deal", "i'll be fine")
_GAP = 0.45                   # how much rosier the words must be than the way they were written
_FLOOR = 0.35                 # below this nothing suggests a hard time, so there is nothing to disagree with
_KNOWS_THEM, _KNOWS_THEM_WELL = 0.3, 0.6


@dataclass(frozen=True)
class Gap:
    found: bool = False
    confidence: float = 0.0
    opening: str = Opening.NONE.value


def compare(message: str, emotion: EmotionClassification, background: BackgroundEmotionalState,
            vulnerability: float = 0.0, closeness: float = 0.0) -> Gap:
    """Open sadness is not a gap: only words rosier than the signs behind them are."""
    felt = 0.2 - 1.2 * vulnerability                 # the same sign as valence: hard time, below zero
    size = max(0.0, emotion.valence - felt) if vulnerability >= _FLOOR else 0.0
    text = message.lower().replace("’", "'")
    brushed_off = sum(phrase in text for phrase in _BRUSHING_OFF)
    if size <= _GAP and not (brushed_off and background.bes_label in NEGATIVE_DRIFT):
        return Gap()
    confidence = min(0.95, 0.4 + 0.4 * size + 0.15 * brushed_off)
    if confidence < 0.5 or closeness < _KNOWS_THEM:  # unsure, or too new to each other: just remember it
        opening = Opening.NONE
    elif closeness >= _KNOWS_THEM_WELL and confidence > 0.8 and emotion.valence > 0.2:
        opening = Opening.SAY_SO
    else:
        opening = Opening.LEAVE_ROOM
    return Gap(True, confidence, opening.value)
