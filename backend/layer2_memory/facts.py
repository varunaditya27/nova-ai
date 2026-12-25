"""SC-3 · The life of a fact (architecture doc §5).

A fact is a short sentence about the user ("Is allergic to peanuts"). It is learned from what they
say, confirmed when it comes up again, replaced when a newer sentence is about the same thing, and
retired when they say it is over. Retired facts stay in the store, deprecated, so the audit trail
can show them; they never reach a prompt again.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from .embedding import cosine_similarity
from .schemas import SemanticMemory

# Cosine at which two facts are about the same thing. Measured with nomic-embed-text: rewordings and
# negations of one fact score 0.85-0.95, different facts of the same shape at most 0.71.
SAME_SUBJECT = 0.85
_RELATED = 0.6               # close enough to be worth asking whether both can be true
# A person has one of each of these at a time, so a new one replaces the old one.
_ONE_AT_A_TIME = ("lives in ", "lives with ", "works at ", "works as ", "studies at ", "goes by ")


def same_subject(existing: list[SemanticMemory], text: str, embedding: list[float]) -> Optional[SemanticMemory]:
    """The fact a new sentence restates or replaces, if there is one."""
    low = text.lower()
    for prefix in _ONE_AT_A_TIME:
        if low.startswith(prefix):
            for fact in existing:
                if fact.statement.lower().startswith(prefix):
                    return fact
    scored = [(cosine_similarity(f.embedding, embedding), f) for f in existing if f.embedding]
    best = max(scored, key=lambda pair: pair[0], default=(0.0, None))
    return best[1] if best[0] >= SAME_SUBJECT else None


def new_fact(user_id, text: str, embedding: list[float], now: datetime, source_message_id: str) -> SemanticMemory:
    return SemanticMemory(
        user_id=user_id, statement=text, embedding=embedding, confidence=0.7, evidence_count=1,
        created_at=now, last_confirmed_at=now, source_message_ids=[source_message_id] if source_message_id else [])


def reword(fact: SemanticMemory, text: str, embedding: list[float], now: datetime,
           source_message_id: str) -> None:
    """The newest wording wins; hearing it again makes it surer."""
    fact.statement, fact.embedding = text, embedding
    fact.evidence_count += 1
    fact.confidence = min(0.95, fact.confidence + 0.05)
    fact.last_confirmed_at = now
    if source_message_id:
        fact.source_message_ids.append(source_message_id)


def retire(fact: SemanticMemory, now: datetime) -> None:
    fact.is_deprecated = True
    fact.last_contradicted_at = now


def worth_comparing(facts: list[SemanticMemory], since: Optional[datetime]) -> list[tuple[SemanticMemory, SemanticMemory]]:
    """(older, newer) pairs that may say the same thing twice or contradict each other, closest first: each fact learned
    since the last look, against the fact nearest to it."""
    pairs = {}
    for fact in facts:
        if not fact.embedding or (since is not None and fact.last_confirmed_at <= since):
            continue
        others = [f for f in facts if f is not fact and f.embedding]
        near = max(others, key=lambda f: cosine_similarity(f.embedding, fact.embedding), default=None)
        if near is None or (about := cosine_similarity(near.embedding, fact.embedding)) < _RELATED:
            continue
        older, newer = sorted((fact, near), key=lambda f: f.last_confirmed_at)
        pairs[older.memory_id, newer.memory_id] = (about, older, newer)
    return [(older, newer) for _, older, newer in sorted(pairs.values(), key=lambda p: p[0], reverse=True)]


def facts_for(facts: list[SemanticMemory], query_embedding: list[float],
              relevant: int = 8, standing: int = 8) -> list[SemanticMemory]:
    """The facts one reply gets to see: the ones closest to the message, plus the ones Nova is surest
    of. Few enough to all fit is the normal case, and then they all do."""
    if len(facts) <= relevant + standing:
        return list(facts)
    by_message = sorted(facts, key=lambda f: cosine_similarity(f.embedding, query_embedding)
                        if f.embedding else 0.0, reverse=True)[:relevant]
    by_standing = sorted((f for f in facts if f not in by_message),
                         key=lambda f: (f.evidence_count, f.last_confirmed_at or f.created_at), reverse=True)
    return by_message + by_standing[:standing]
