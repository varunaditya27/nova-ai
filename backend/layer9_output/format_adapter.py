"""SC-1 — Format Adapter: how the finished reply looks on the page (doc §3).

Deterministic, and the last step of every reply. Conversation is prose; a technical answer may keep
its lists and bold; nothing decorates a hard moment. Whatever sits inside a code block is never
touched, because there every space and symbol means something."""

from __future__ import annotations

import re

from backend.layer9_output.schemas import UserFormatProfile

_CODE = re.compile(r"(```.*?(?:```|\Z)|`[^`\n]+`)", re.DOTALL)
_HEADING = re.compile(r"^#{1,6}\s+", re.MULTILINE)
_RULE = re.compile(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$\n?", re.MULTILINE)
_LIST_MARK = re.compile(r"^[ \t]*(?:[-*•]|\d+[.)])[ \t]+", re.MULTILINE)
_BOLD = re.compile(r"\*\*(.+?)\*\*|__(.+?)__", re.DOTALL)
# Pictographs only. Arrows, ticks and maths symbols are punctuation, not decoration.
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U0001F1E6-\U0001F1FF☀-⛿✅✨❤⭐⭕]️?")

_LISTS_WELCOME = {"technical_discussion", "goal_planning"}
_NO_EMOJI = {"crisis", "emotional_support", "technical_discussion"}
_USES_EMOJI = 0.05            # share of their own messages with one


def _emoji_allowed(mode: str, profile: UserFormatProfile) -> int:
    return 0 if mode in _NO_EMOJI or profile.emoji_usage_rate < _USES_EMOJI else 1


def _shape_prose(text: str, lists: bool) -> str:
    text = _RULE.sub("", _HEADING.sub("", text))
    if not lists:
        text = _BOLD.sub(lambda m: m.group(1) or m.group(2), _LIST_MARK.sub("", text))
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+\n", "\n", text))


def format_reply(text: str, mode: str, profile: UserFormatProfile) -> str:
    """The reply as it should be delivered in ``mode`` to someone with these habits."""
    lists = (mode in _LISTS_WELCOME or profile.wants_bullets) and not profile.wants_plain \
        and mode not in ("crisis", "emotional_support")
    left = _emoji_allowed(mode, profile)

    def limit(match) -> str:
        nonlocal left
        left -= 1
        return match.group(0) if left >= 0 else ""

    parts = _CODE.split(text)
    for i in range(0, len(parts), 2):                      # odd parts are code
        prose = _shape_prose(parts[i], lists)
        parts[i] = re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", EMOJI.sub(limit, prose))
    return "".join(parts).strip() or text
