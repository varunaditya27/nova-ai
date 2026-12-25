"""UserFormatProfile — how they like replies to look (doc §6)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class UserFormatProfile:
    asked_length: str = ""                    # short | long, only when they asked for it
    wants_bullets: bool = False
    wants_plain: bool = False
    emoji_usage_rate: float = 0.0             # share of their messages with an emoji, smoothed
