"""SC-1 — Social Graph Manager (architecture doc §3).

Maintains a structured, persistent model of every named person in the user's social
world — built *exclusively* from what the user has stated, never inferred (§13
principle 2). The graph is the substrate every other Layer 5 sub-component reasons over.

Deterministic; the only embedding-dependent step (semantic entity resolution) accepts
an injected ``similarity_fn`` with a token-overlap default so the layer runs offline.

The graph itself is persisted/updated by the Layer 2 State Updater after each session
(§3.3); this module provides the pure functions that updater (and the orchestrator) use:
entity resolution and node creation.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Optional

from backend.layer5_relationship.schemas import RelationshipType, SocialNode

# Relationship words → type, most specific first (architecture doc §3.4). Matched as whole words:
# as substrings, "a great moment with Kiran" made Kiran family ("mom") and "my lab partner" a spouse.
_RELATIONSHIP_WORDS: list[tuple[str, str]] = [
    (r"ex|ex[- ](boyfriend|girlfriend|husband|wife|partner)", RelationshipType.EX.value),
    (r"(lab|project|study|class) ?(partner|mate)s?|classmates?|labmates?|batchmates?|roommates?|"
     r"flatmates?|hostel ?mates?", RelationshipType.PEER_ACADEMIC.value),
    (r"(business|work|gym|tennis) partner|co-?founder|colleagues?|co-?workers?|team ?mates?",
     RelationshipType.COLLEAGUE.value),
    (r"best friend|close friend|bestie", RelationshipType.CLOSE_FRIEND.value),
    (r"sister|brother|mom|mum|mumm?y|mother|dad|papa|father|parents?|siblings?|son|daughter|amma|appa|"
     r"behen|bhai|didi", RelationshipType.FAMILY_IMMEDIATE.value),
    (r"cousin|aunt|aunty|uncle|grandma|grandpa|grandmother|grandfather|niece|nephew|nani|dadi|"
     r"nana|dada|ajji|thatha", RelationshipType.FAMILY_EXTENDED.value),
    (r"boyfriend|girlfriend|husband|wife|spouse|fianc[eé]e?|partner", RelationshipType.ROMANTIC_PARTNER.value),
    (r"manager|boss|supervisor|team lead", RelationshipType.MANAGER.value),
    (r"mentor", RelationshipType.MENTOR.value),
    (r"professor|prof|doctor|landlord|teacher|sir|ma'am", RelationshipType.AUTHORITY_FIGURE.value),
    (r"friend|buddy|dost", RelationshipType.FRIEND.value),
]

# Entity-resolution thresholds (architecture doc §3.4).
_ALIAS_MATCH_CONFIDENCE = 0.95
_RELATIONSHIP_MATCH_CONFIDENCE = 0.70
_SEMANTIC_MATCH_FLOOR = 0.82
_RESOLUTION_FLOOR = 0.65
_TENTATIVE_LOW = 0.65
_TENTATIVE_HIGH = 0.80


def infer_relationship_from_context(mention: str, context: str) -> Optional[str]:
    """Relationship type from how the user *names* the person (§3.4): "my sister Priya", "Priya, my
    sister", or a mention that is itself the word ("my sister"). A relationship word elsewhere in
    the sentence is about someone else ("Ravi's wife is lovely")."""
    who = mention.lower().strip()
    text, name = f" {context.lower()} ", re.escape(who)
    for words, rel_type in _RELATIONSHIP_WORDS:
        if (re.fullmatch(rf"(my |mera |meri )?(\w+ )?({words})", who)
                or re.search(rf"\bmy (\w+ ){{0,2}}?({words}),? {name}\b", text)
                or re.search(rf"\b{name}(,| is| was)? my (\w+ ){{0,2}}?({words})\b", text)):
            return rel_type
    return None


def is_tentative_match(confidence: float) -> bool:
    """A match in [0.65, 0.80) is tentative — confirmed over later sessions (§3.4)."""
    return _TENTATIVE_LOW <= confidence < _TENTATIVE_HIGH


def resolve_entity(
    mention: str,
    context: str,
    existing_nodes: list[SocialNode],
    similarity_fn: Optional[Callable[[str, str], float]] = None,
) -> tuple[Optional[str], float]:
    """Resolve a mention to an existing node (architecture doc §3.4).

    Returns ``(person_id, confidence)`` for a match, or ``(None, 0.0)`` for a new entity.
    Tries, in order: alias/name match (0.95), relationship-type-from-context match (0.70),
    and an injected semantic similarity (when > 0.82). Matches below 0.65 are treated as
    new entities.
    """
    mention_l = mention.lower().strip()
    candidates: list[tuple[str, float]] = []

    for node in existing_nodes:
        aliases = [a.lower() for a in node.name_aliases] + [node.display_name.lower()]
        if mention_l in aliases:
            candidates.append((node.person_id, _ALIAS_MATCH_CONFIDENCE))
            continue

        inferred = infer_relationship_from_context(mention, context)
        if inferred and inferred == node.relationship_type:
            candidates.append((node.person_id, _RELATIONSHIP_MATCH_CONFIDENCE))
            continue

        if similarity_fn is not None:
            sim = similarity_fn(
                f"{mention} {context}",
                f"{node.display_name} {node.relationship_subtype or ''}",
            )
            if sim > _SEMANTIC_MATCH_FLOOR:
                candidates.append((node.person_id, sim))

    if not candidates:
        return None, 0.0

    best = max(candidates, key=lambda x: x[1])
    if best[1] < _RESOLUTION_FLOOR:
        return None, 0.0
    return best


def create_node(
    display_name: str,
    relationship_type: str = RelationshipType.UNKNOWN.value,
    now: Optional[datetime] = None,
    **kwargs,
) -> SocialNode:
    """Create a new social node from a user mention (architecture doc §3.3 Rule 1)."""
    now = now or datetime.now(timezone.utc)
    return SocialNode(
        display_name=display_name,
        name_aliases=[display_name],
        relationship_type=relationship_type,
        first_mentioned=now,
        last_mentioned=now,
        mention_count=1,
        data_source="user_stated",
        **kwargs,
    )
