"""Layer 6 — Proactivity: when Nova writes first.

``intake`` reasons to write, ``choosing`` whether now, and about what, ``message`` the words. Silence is the default."""

from backend.layer6_proactivity.choosing import (
    GAP,
    cannot_wait,
    expire,
    priority,
    unanswered_backoff,
    why_not_now,
    why_not_this,
)
from backend.layer6_proactivity.intake import (
    on_a_day_come_round,
    on_goal_date,
    on_long_silence,
    on_look_back,
    on_pattern,
    on_quiet_after_a_hard_talk,
    on_thread_due,
)
from backend.layer6_proactivity.message import examples, write_first

__all__ = [
    "GAP", "cannot_wait", "examples", "expire", "on_a_day_come_round", "on_goal_date", "on_long_silence", "on_look_back",
    "on_pattern", "on_quiet_after_a_hard_talk", "on_thread_due", "priority", "unanswered_backoff", "why_not_now",
    "why_not_this", "write_first",
]
