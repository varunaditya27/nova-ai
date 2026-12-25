"""How Layer 10 writes: Nova, in the journal she keeps with the user, about what actually happened.

Every piece gets its evidence in the prompt. Asked for prose about a date with nothing to go on, a model can only
invent, and a made-up memory is worse than none."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterable, Sequence

from backend.layer10_longitudinal.schemas import EmotionalRecord, EpisodicRecord

logger = logging.getLogger(__name__)

# (system, prompt) -> JSON text
NarrateFn = Callable[[str, str], str]

_SYSTEM = """You are Nova, writing in the journal you keep with someone you talk to. Write to them as "you", in plain, warm, exact sentences, the way a friend with a good memory would. Use only the evidence given: no new events, no guesses about feelings, no advice, no praise that the evidence does not earn. Say the hard parts plainly. No numbers of sessions, no scores, no "journey", "resilience", "rollercoaster" or "testament". Return JSON only."""
_MOST = 12
_ENOUGH_MOODS = 3
_DIFFERENT = 0.15


def narrate(narrate_fn: NarrateFn, task: str, evidence: Sequence[str], keys: str) -> dict:
    """The model's JSON, or {} when there is nothing to write from or it could not be written."""
    evidence = [line for line in evidence if line]
    if not evidence:
        return {}
    prompt = f"{task}\n\nEvidence:\n" + "\n".join(f"- {line}" for line in evidence) + f"\n\nReturn JSON: {keys}"
    try:
        data = json.loads(narrate_fn(_SYSTEM, prompt))
    except Exception:
        logger.exception("journal entry not written; using the plain record instead")
        return {}
    return data if isinstance(data, dict) else {}


def text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def texts(value, most: int = 5) -> list[str]:
    return [text(v) for v in value if text(v)][:most] if isinstance(value, list) else []


def weightiest(records: Iterable[EpisodicRecord], most: int = _MOST) -> list[EpisodicRecord]:
    """The moments that mattered most, in the order they happened."""
    return sorted(sorted(records, key=lambda r: r.importance_score, reverse=True)[:most], key=lambda r: r.date)


def dated(records: Iterable[EpisodicRecord]) -> list[str]:
    return [f"{r.date:%d %B}: {r.title}" for r in records]


def average(moods: Sequence[EmotionalRecord]) -> float | None:
    """None when there is too little to say anything."""
    return sum(m.valence for m in moods) / len(moods) if len(moods) >= _ENOUGH_MOODS else None


def compare(now: float | None, before: float | None) -> str:
    """"lighter", "heavier", or "" when it is about the same or unknown."""
    if now is None or before is None or abs(now - before) < _DIFFERENT:
        return ""
    return "lighter" if now > before else "heavier"
