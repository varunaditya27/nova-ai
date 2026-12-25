"""What keeps happening between the user and the people in their life. Looked for in the background over the whole
history: a pattern read off one message is a false alarm."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timedelta

from backend.layer5_relationship.events import PLAIN
from backend.layer5_relationship.schemas import (
    SocialEvent,
    SocialEventType,
    SocialGraph,
    SocialNode,
    SocialPattern,
    SocialPatternType,
)

_ALIKE = 0.72                  # two notes about the same quarrel
_MONTH = timedelta(days=30)
_ENOUGH_TIME = timedelta(days=21)      # three fights in one bad week are one fight
_USED_TO = 5                   # mentions within two months that make someone a regular
_QUIET_FOR = timedelta(days=45)


def _pattern(kind: SocialPatternType, people: Sequence[str], text: str, times: int, last: datetime) -> SocialPattern:
    return SocialPattern(pattern_type=kind.value, person_ids_involved=list(people), plain_language_description=text,
                         pattern_confidence=min(0.95, 0.5 + 0.1 * times), last_observed=last)


def _of(events: Sequence[SocialEvent], kind: SocialEventType) -> list[SocialEvent]:
    return [e for e in events if e.event_type == kind.value]


def _spread(events: Sequence[SocialEvent]) -> bool:
    return events[-1].reported_timestamp - events[0].reported_timestamp >= _ENOUGH_TIME


def _same_quarrel(fights: list[SocialEvent], alike: Callable[[str, str], float]) -> list[SocialEvent]:
    """The largest set of fights about one thing. A fight Nova has no words for is about nothing she can name."""
    groups: list[list[SocialEvent]] = []
    for fight in (f for f in fights if f.summary not in PLAIN):
        home = next((g for g in groups if any(alike(fight.summary, other.summary) >= _ALIKE for other in g)), None)
        home.append(fight) if home else groups.append([fight])
    return max(groups, key=len, default=[])


def _between(node: SocialNode, events: list[SocialEvent], alike) -> list[SocialPattern]:
    kind, found, name = SocialPatternType, [], node.display_name
    fights = _of(events, SocialEventType.CONFLICT_ONSET)
    if len(fights) >= 3 and _spread(fights):
        same = _same_quarrel(fights, alike)
        text = (f"You and {name} keep coming back to the same fight: {same[-1].summary.rstrip('.')}." if len(same) >= 2
                else f"You and {name} have fallen out {len(fights)} times that you've told me about.")
        found.append(_pattern(kind.RECURRING_CONFLICT_TOPIC, [node.person_id], text, len(fights),
                              fights[-1].reported_timestamp))
    let_down = _of(events, SocialEventType.SUPPORT_WITHHELD)
    if len(let_down) >= 2 and _spread(let_down):
        found.append(_pattern(kind.RECURRING_SUPPORT_FAILURE, [node.person_id],
                              f"{name} hasn't been there when you needed it, {len(let_down)} times now.",
                              len(let_down), let_down[-1].reported_timestamp))
    there = _of(events, SocialEventType.SUPPORT_RECEIVED)
    if len(there) >= 3 and _spread(there):
        found.append(_pattern(kind.RECURRING_POSITIVE_REINFORCEMENT, [node.person_id],
                              f"{name} keeps turning up for you: {len(there)} times that you've told me about.",
                              len(there), there[-1].reported_timestamp))
    return found


def _gone_quiet(node: SocialNode, now: datetime) -> list[SocialPattern]:
    """Someone they used to talk about often and have not mentioned for a good while."""
    if node.last_mentioned is None or now - node.last_mentioned < _QUIET_FOR:
        return []
    regular = [m for m in node.mentions if node.last_mentioned - m <= 2 * _MONTH]
    if len(regular) < _USED_TO:
        return []
    return [_pattern(SocialPatternType.GONE_QUIET, [node.person_id],
                     f"You used to talk about {node.display_name} a lot, and haven't for a while.", 3, node.last_mentioned)]


def _withdrawing(graph: SocialGraph, now: datetime) -> list[SocialPattern]:
    """Talking about people less, month after month."""
    mentions = [m for node in graph.nodes.values() for m in node.mentions]
    months = [sum(now - (n + 1) * _MONTH < m <= now - n * _MONTH for m in mentions) for n in (2, 1, 0)]
    if months[0] < _USED_TO or not months[0] > months[1] > months[2] or months[2] > months[0] / 2:
        return []
    return [_pattern(SocialPatternType.SOCIAL_WITHDRAWAL_PATTERN, [],
                     "You've been talking about the people in your life less and less these past months.", 2, now)]


def detect_patterns(graph: SocialGraph, events: Sequence[SocialEvent], now: datetime,
                    alike: Callable[[str, str], float]) -> list[SocialPattern]:
    """``alike``: how close two notes are in meaning, 0 to 1."""
    found = _withdrawing(graph, now)
    for person_id, node in graph.nodes.items():
        theirs = sorted((e for e in events if e.person_id == person_id), key=lambda e: e.reported_timestamp)
        found += [*_between(node, theirs, alike), *_gone_quiet(node, now)]
    let_go = sorted(_of(events, SocialEventType.USER_AVOIDED_CONFLICT), key=lambda e: e.reported_timestamp)
    people = sorted({e.person_id for e in let_go} & set(graph.nodes))
    if len(let_go) >= 3 and len(people) >= 2:
        found.append(_pattern(SocialPatternType.CONFLICT_AVOIDANCE_PATTERN, people,
                              "When something bothers you, you tend to let it go rather than say it, "
                              "and not only with one person.",
                              len(let_go), let_go[-1].reported_timestamp))
    return found
