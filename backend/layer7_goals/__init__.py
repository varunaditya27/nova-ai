"""Layer 7 — Goals: what they are working toward, why, and how it is going.

``reader`` hears a goal and what they say about it, ``steps`` breaks a new one down, ``progress`` keeps score from ordinary
talk, ``mentioning`` what a reply is told. A goal belongs to them: it goes quiet by itself and is only dropped by them."""

from backend.layer7_goals.mentioning import by_relevance, closeness, heard_about, in_words, say_about
from backend.layer7_goals.progress import (
    check_in,
    gives_up,
    let_rest,
    moved,
    pause,
    reach_milestone,
    record,
    signal,
    take_in,
)
from backend.layer7_goals.reader import Heard, might_be_about_a_goal, read_goal
from backend.layer7_goals.schemas import OPEN, Goal, GoalEventType, GoalStatus, NoteKind
from backend.layer7_goals.steps import plan

__all__ = [
    "OPEN",
    "Goal",
    "GoalEventType",
    "GoalStatus",
    "Heard",
    "NoteKind",
    "by_relevance",
    "check_in",
    "closeness",
    "heard_about",
    "in_words",
    "let_rest",
    "might_be_about_a_goal",
    "moved",
    "plan",
    "reach_milestone",
    "read_goal",
    "record",
    "say_about",
    "gives_up",
    "pause",
    "signal",
    "take_in",
]
