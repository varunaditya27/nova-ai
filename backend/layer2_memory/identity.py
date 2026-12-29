"""What Nova believes about herself, and how talking with someone changes it.

A belief resists change by how much of her it is. Reasons against it add up across conversations until there are enough;
then it is rewritten, and what she used to think is kept. The safety policies never change."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime

from .schemas import BeliefUpdateEvent, IdentityContradiction, IdentityMemory

# (belief, contradiction) -> the belief reworded.
BeliefGenerator = Callable[[IdentityMemory, IdentityContradiction], str]
_NOISE = 0.15                  # a model asked for a score gives one; below this it means nothing


def update_threshold(centrality: float) -> float:
    return 0.5 * (1.0 + centrality * centrality)


def apply_identity_update(belief: IdentityMemory, contradiction: IdentityContradiction, *, now: datetime,
                          generate_fn: BeliefGenerator) -> bool:
    """True if the belief was rewritten. If not, the reason still counts next time."""
    if belief.is_immutable:
        return False
    belief.doubts.append(contradiction.strength)
    if sum(belief.doubts) < update_threshold(belief.centrality):
        return False
    reworded = generate_fn(belief, contradiction)
    if not reworded or reworded == belief.statement:
        return False
    belief.update_history.append(BeliefUpdateEvent(now, belief.statement))
    belief.statement, belief.doubts = reworded, []
    return True


_CONTRADICTION_SYSTEM = """Nova is an AI companion who holds the beliefs about herself listed below. Read the user's message and decide whether it gives Nova real reason to reconsider any of them: the user says she behaved in a way that contradicts one, or asks her to be different.

Return JSON: {"contradictions": [{"id": "B1", "score": 0 to 1, "reason": short string}]}. Most messages contradict nothing: return {"contradictions": []}. Never include a belief the message is merely about."""


def detect_identity_contradictions(
    read_fn: Callable[[str, list, str], str], message: str, beliefs: list[IdentityMemory],
) -> list[IdentityContradiction]:
    """One call over every belief that may change. ``read_fn(system, history, prompt)`` returns JSON text."""
    open_beliefs = [b for b in beliefs if not b.is_immutable]
    if not open_beliefs:
        return []
    by_id = {f"B{n}": b for n, b in enumerate(open_beliefs, 1)}
    listing = "\n".join(f"{key}: {b.statement}" for key, b in by_id.items())
    data = json.loads(read_fn(_CONTRADICTION_SYSTEM, [], f"{listing}\n\nThe user said: {message[:2000]}\n\nJSON:"))

    found = []
    for entry in (data.get("contradictions") or []) if isinstance(data, dict) else []:
        belief = by_id.get(str(entry.get("id"))) if isinstance(entry, dict) else None
        try:
            score = min(1.0, float(entry.get("score", 0.0))) if belief else 0.0
        except (TypeError, ValueError):
            continue
        if score >= _NOISE:
            found.append(IdentityContradiction(
                belief_id=belief.belief_id, evidence_summary=str(entry.get("reason", ""))[:500], strength=score))
    return found
