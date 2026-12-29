"""SC-4 — User Format Profile: how they like replies to look, learned.

Two kinds of evidence: what they ask for ("keep it short"), which sticks, and habits (their own emoji),
which move slowly. A remark only counts when it is about Nova's replies: "I made a shopping list" is
not a request for bullet points and "explain" does not contain "plain"."""

from __future__ import annotations

import re
from typing import Optional

from backend.layer9_output.format_adapter import EMOJI
from backend.layer9_output.schemas import UserFormatProfile

_EMA = 0.2                                     # gentle: one message never swings a habit far
_ASK = r"(?:^|[.!?,;]\s*|\b(?:please|pls|can you|could you|just|you)\s+)"
_REQUESTS = (
    ("no_markdown", re.compile(
        r"\b(no(?: more)?|without|stop (?:using|the)) (markdown|bullets?|bullet points|lists|formatting|bold)\b", re.I)),
    ("bullets", re.compile(_ASK + r"(give me |use |make it |as |in )+(a )?(bullets?|bullet points|bulleted list)\b", re.I)),
    ("short", re.compile(
        _ASK + r"(keep|make) (it|your (replies|answers|messages)|them|this) (short|brief|concise)"
        r"|\b(be|answer) (more )?(brief|concise)\b|\bshorter (replies|answers|messages|please|pls)\b"
        r"|\b(your|these) (replies|answers|messages) are (too|so) long\b|\btoo long,? (didn'?t|dont|don'?t)\b"
        r"|^\W*(shorter|tl;?dr)\W*$", re.I)),
    ("long", re.compile(
        r"\b(your|these) (replies|answers|messages) are (too|so) short\b|\blonger (replies|answers|messages)\b"
        r"|" + _ASK + r"(write|say|answer) (more|longer|in more detail|in depth)\b", re.I)),
)


def classify_format_feedback(text: str) -> Optional[str]:
    """``short`` | ``long`` | ``bullets`` | ``no_markdown`` when they asked for one, else None."""
    return next((name for name, pattern in _REQUESTS if pattern.search(text or "")), None)


def update_format_profile(profile: UserFormatProfile, message: str) -> UserFormatProfile:
    """Fold one of their messages into the profile."""
    asked = classify_format_feedback(message)
    if asked in ("short", "long"):
        profile.asked_length = asked
    elif asked == "bullets":
        profile.wants_bullets, profile.wants_plain = True, False
    elif asked == "no_markdown":
        profile.wants_bullets, profile.wants_plain = False, True
    used = 1.0 if EMOJI.search(message or "") else 0.0
    profile.emoji_usage_rate = (1.0 - _EMA) * profile.emoji_usage_rate + _EMA * used
    return profile
