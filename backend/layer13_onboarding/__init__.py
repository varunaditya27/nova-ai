"""Layer 13 — Onboarding: the first few conversations (docs/layer-13-architecture.md).

    SC-1  questions.py    what Nova may ask while they are new: one a sitting, only when it fits
    SC-2  graduation.py   when they stop being new

Everything Nova learns in this period goes where everything else does (Layer 2's Keeper), so there is
no second, private copy of the user here to fall out of step or to forget to forget.
"""

from backend.layer13_onboarding.graduation import has_settled_in
from backend.layer13_onboarding.questions import Question, next_question

__all__ = ["Question", "has_settled_in", "next_question"]
