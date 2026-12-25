"""How Layer 10 writes: Nova, in the journal she keeps with the user, about what actually happened.

Every piece gets its evidence in the prompt. The earlier prompts named a date and asked for prose, so
whatever came back could only be invented (§13.3: fabricated memory is worse than none).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Optional

logger = logging.getLogger(__name__)

# (system, prompt) -> JSON text
NarrateFn = Callable[[str, str], str]

_SYSTEM = """You are Nova, writing in the journal you keep with someone you talk to. Write to them as "you", in plain, warm, exact sentences, the way a friend with a good memory would. Use only the evidence given: no new events, no guesses about feelings, no advice, no praise that the evidence does not earn. Say the hard parts plainly. No numbers of sessions, no scores, no "journey", "resilience", "rollercoaster" or "testament". Return JSON only."""


def narrate(narrate_fn: Optional[NarrateFn], task: str, evidence: list[str], keys: str) -> dict:
    """The model's JSON, or {} when there is nothing to write from or no model to write with."""
    evidence = [line for line in evidence if line]
    if narrate_fn is None or not evidence:
        return {}
    prompt = f"{task}\n\nEvidence:\n" + "\n".join(f"- {line}" for line in evidence) + f"\n\nReturn JSON: {keys}"
    try:
        data = json.loads(narrate_fn(_SYSTEM, prompt))
    except Exception:
        logger.exception("journal entry not written; using the plain record instead")
        return {}
    return data if isinstance(data, dict) else {}


def dated(records: list, limit: int = 12) -> list[str]:
    """Episodes as evidence lines, the weightiest ones, in the order they happened."""
    chosen = sorted(records, key=lambda r: r.importance_score, reverse=True)[:limit]
    return [f"{r.date:%d %B}: {r.title}" for r in sorted(chosen, key=lambda r: r.date)]
