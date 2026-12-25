"""SC-2 — when they stop being new (doc §5): once Nova knows the basics, or after enough sittings."""

from __future__ import annotations

_FACTS = 5
_MIN_SITTINGS = 3          # knowing a lot after one long evening is not knowing someone


def has_settled_in(sittings: int, enough_sittings: int, knows_name: bool, facts: int) -> bool:
    return sittings >= enough_sittings or (sittings >= _MIN_SITTINGS and knows_name and facts >= _FACTS)
