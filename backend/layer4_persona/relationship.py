"""How well Nova and this person know each other. It grows by sittings, fastest early on, and more when they
told her something hard. The stage decides how familiar she may be, not only how she sounds."""

from __future__ import annotations

from dataclasses import dataclass

# (sittings up to and including, stage); past the last one they are close.
_STAGES = ((3, "new"), (15, "acquaintance"), (40, "developing"), (100, "established"))
_MOST = 0.08                    # the most one sitting can add


@dataclass
class RelationshipState:
    tie_strength: float = 0.0
    total_sessions: int = 0
    total_messages_exchanged: int = 0
    vulnerability_moments: int = 0          # sittings in which they told Nova something hard
    stage: str = "new"
    # Learned from how they write (``style_learning.py``): 0 to 1, 0.5 until there is something to go on.
    formality_preference: float = 0.5
    response_length_preference: float = 0.5
    question_tolerance: float = 0.5
    unsolicited_advice_tolerance: float = 0.5


def stage_for_sessions(sittings: int) -> str:
    return next((stage for limit, stage in _STAGES if sittings <= limit), "close")


def grow(state: RelationshipState, *, messages: int, strongest_feeling: float, opened_up: bool) -> None:
    """Close the books on one sitting."""
    gained = 0.02 + (0.04 if opened_up else 0) + (0.01 if messages > 20 else 0) + (0.02 if strongest_feeling > 0.6 else 0)
    state.tie_strength = min(1.0, state.tie_strength + min(gained, _MOST) * (1.0 - state.tie_strength))
    state.vulnerability_moments += int(opened_up)
