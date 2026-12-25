"""SC-4 · Identity memory — update threshold, belief update, and contradiction detection
(architecture doc §6.3, §6.4).

Identity Memory is Nova's self-model. Beliefs resist change in proportion to their centrality;
immutable safety policies never change. Contradicting evidence must accumulate across sessions
past the centrality-scaled threshold before a belief is rewritten.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from .schemas import BeliefUpdateEvent, IdentityContradiction, IdentityEvidence, IdentityMemory

# A belief-statement generator: (belief, contradiction) → new statement.
BeliefGenerator = Callable[[IdentityMemory, IdentityContradiction], str]

# Below this, a single call's contradiction_score is treated as noise, not evidence — protects
# accumulated evidence_against from drifting upward on marginal/uncertain LLM signal.
_CONTRADICTION_FLOOR = 0.15


def update_threshold(centrality: float) -> float:
    """threshold(centrality) = 0.5 × (1 + centrality²). Scales resistance with centrality (§6.3)."""
    return 0.5 * (1.0 + centrality * centrality)


def apply_identity_update(
    belief: IdentityMemory,
    contradiction: IdentityContradiction,
    *,
    now: datetime,
    generate_fn: BeliefGenerator,
) -> bool:
    """Update an identity belief if accumulated contradictory evidence crosses threshold (§6.4).

    Immutable beliefs never update. Returns ``True`` if the belief was rewritten. When
    ``generate_fn`` returns nothing new, the evidence is still recorded, so a later turn can pick up
    where this one left off.
    """
    if belief.is_immutable:
        return False

    total_evidence = sum(e.strength for e in belief.evidence_against) + contradiction.strength
    threshold = belief.update_threshold or update_threshold(belief.centrality)
    evidence_entry = IdentityEvidence(
        summary=contradiction.evidence_summary, strength=contradiction.strength,
        session_id=contradiction.session_id, recorded_at=now,
    )

    if total_evidence < threshold:
        belief.evidence_against.append(evidence_entry)
        return False

    new_statement = generate_fn(belief, contradiction)
    if not new_statement or new_statement == belief.statement:
        belief.evidence_against.append(evidence_entry)
        return False

    belief.update_history.append(
        BeliefUpdateEvent(
            updated_at=now,
            prior_statement=belief.statement,
            new_statement=new_statement,
            triggering_session_id=contradiction.session_id,
            evidence_strength=contradiction.strength,
            update_reason=contradiction.evidence_summary,
        )
    )
    belief.statement = new_statement
    belief.last_updated = now
    belief.evidence_against = []   # spent — the new statement starts with a clean slate
    return True


_CONTRADICTION_SYSTEM = """Nova is an AI companion who holds the beliefs about herself listed below. Read the user's message and decide whether it gives Nova real reason to reconsider any of them: the user says she behaved in a way that contradicts one, or asks her to be different.

Return JSON: {"contradictions": [{"id": "B1", "score": 0 to 1, "reason": short string}]}. Most messages contradict nothing: return {"contradictions": []}. Never include a belief the message is merely about."""


def detect_identity_contradictions(
    read_fn: Callable[[str, list, str], str], message: str, beliefs: list[IdentityMemory], session_id: UUID,
) -> list[IdentityContradiction]:
    """SC-4 contradiction detection (§6.4): one call over every belief that may change.
    ``read_fn(system, history, prompt)`` returns JSON text."""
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
        if score >= _CONTRADICTION_FLOOR:
            found.append(IdentityContradiction(
                belief_id=belief.belief_id, evidence_summary=str(entry.get("reason", ""))[:500],
                contradiction_score=score, session_id=session_id, strength=score))
    return found
