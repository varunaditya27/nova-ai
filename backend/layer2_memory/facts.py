"""The life of a fact.

A fact is a short sentence about the user ("Lives in Pune"). It is learned from what they say, surer each time it comes
up, and when it changes the newer sentence takes its place and remembers what it replaced: someone who moved to Delhi
has still lived in Pune. A fact that ends with nothing in its place is kept with the day it ended, for when they ask."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Optional

from .embedding import cosine_similarity
from .schemas import EarlierFact, SemanticMemory

# Cosine at which two facts are about the same thing. Measured with nomic-embed-text: rewordings and
# negations of one fact score 0.85-0.95, different facts of the same shape at most 0.71.
SAME_SUBJECT = 0.85
_SAID_ONCE = 0.7
_CHANGES_KEPT = 5
_A_WHILE = timedelta(days=180)
_RELATED = 0.6               # close enough to be worth asking whether both can be true
# A person has one of each of these at a time, so a new one replaces the old one.
_ONE_AT_A_TIME = re.compile(r"(?:is )?(?:(liv)(?:es|ing) (in|with)|(work)(?:s|ing) (at|as)|(stud)(?:ies|ying) (at)"
                            r"|(goe)s (by))\b", re.IGNORECASE)


def _slot(statement: str) -> str:
    """"Lives in", "Living in" and "Is living in" are one place to live."""
    found = _ONE_AT_A_TIME.match(statement)
    return " ".join(filter(None, found.groups())).lower() if found else ""


def same_subject(existing: list[SemanticMemory], text: str, embedding: list[float]) -> Optional[SemanticMemory]:
    """The fact a new sentence restates or replaces, if there is one."""
    if slot := _slot(text):
        for fact in existing:
            if _slot(fact.statement) == slot:
                return fact
    scored = [(cosine_similarity(f.embedding, embedding), f) for f in existing if f.embedding]
    best = max(scored, key=lambda pair: pair[0], default=(0.0, None))
    return best[1] if best[0] >= SAME_SUBJECT else None


def new_fact(user_id, text: str, embedding: list[float], now: datetime, source_message_id: str) -> SemanticMemory:
    return SemanticMemory(
        user_id=user_id, statement=text, embedding=embedding, confidence=_SAID_ONCE, evidence_count=1,
        created_at=now, last_confirmed_at=now, source_message_ids=[source_message_id] if source_message_id else [])


def reword(fact: SemanticMemory, text: str, embedding: list[float], now: datetime,
           source_message_id: str, changed: bool = False) -> None:
    """The newest wording wins. ``changed``: they said it is different now, so what it was is worth keeping too."""
    if (changed or cosine_similarity(fact.embedding, embedding) < SAME_SUBJECT) and text != fact.statement:
        remember_before(fact, fact.statement, now, fact.source_message_ids)
        fact.evidence_count, fact.confidence, fact.source_message_ids = 1, _SAID_ONCE, []
    else:
        fact.evidence_count += 1
        fact.confidence = min(0.95, fact.confidence + 0.05)
    fact.statement, fact.embedding, fact.last_confirmed_at = text, embedding, now
    if source_message_id:
        fact.source_message_ids.append(source_message_id)


def remember_before(fact: SemanticMemory, statement: str, until: datetime, sources: list[str]) -> None:
    fact.earlier = [*fact.earlier, EarlierFact(statement, until, list(sources))][-_CHANGES_KEPT:]


def end(fact: SemanticMemory, now: datetime) -> None:
    """No longer so, and nothing took its place."""
    fact.is_deprecated, fact.ended_at = True, now


def in_words(fact: SemanticMemory, ago: Callable[[datetime], str], now: datetime) -> str:
    """The fact as the reply brief says it, with what it was before. "In second year" was true when they said it."""
    if not fact.earlier:
        told = fact.last_confirmed_at or fact.created_at
        return f"{fact.statement} (told you {ago(told)})" if told and now - told > _A_WHILE else fact.statement
    last = fact.earlier[-1]
    return f"{fact.statement} (so since {ago(last.until)}; before that: {last.statement})"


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
