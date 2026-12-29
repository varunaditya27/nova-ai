"""Who someone is, and how things stand between them and the user."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from backend.layer5_relationship.schemas import RelationshipType, SocialEvent, SocialEventType, SocialNode

# Most specific first, matched as whole words: as substrings, "a great moment with Kiran" made Kiran family ("mom")
# and "my lab partner" a spouse.
_WORDS: list[tuple[str, RelationshipType]] = [
    (r"ex|ex[- ](boyfriend|girlfriend|husband|wife|partner)", RelationshipType.EX),
    (r"(lab|project|study|class) ?(partner|mate)s?|classmates?|labmates?|batchmates?|roommates?|"
     r"flatmates?|hostel ?mates?", RelationshipType.PEER_ACADEMIC),
    (r"(business|work|gym|tennis) partner|co-?founder|colleagues?|co-?workers?|team ?mates?",
     RelationshipType.COLLEAGUE),
    (r"best friend|close friend|bestie", RelationshipType.CLOSE_FRIEND),
    (r"sister|brother|mom|mum|mumm?y|mother|dad|papa|father|parents?|siblings?|son|daughter|amma|appa|"
     r"behen|bhai|didi", RelationshipType.FAMILY_IMMEDIATE),
    (r"cousin|aunt|aunty|uncle|grandma|grandpa|grandmother|grandfather|niece|nephew|nani|dadi|"
     r"nana|dada|ajji|thatha", RelationshipType.FAMILY_EXTENDED),
    (r"boyfriend|girlfriend|husband|wife|spouse|fianc[eé]e?|partner", RelationshipType.ROMANTIC_PARTNER),
    (r"manager|boss|supervisor|team lead", RelationshipType.MANAGER),
    (r"mentor", RelationshipType.MENTOR),
    (r"professor|prof|doctor|landlord|teacher|sir|ma'am", RelationshipType.AUTHORITY_FIGURE),
    (r"friend|buddy|dost", RelationshipType.FRIEND),
]
_VALENCE_STEP, _TREND_STEP = 0.25, 0.3
_MENTIONS_KEPT = 60
_LATELY = timedelta(days=30)
_FIGHT_FADES = timedelta(days=45)      # not brought up for this long: no longer "right now"
_MAKES_PEACE = {SocialEventType.CONFLICT_RESOLUTION.value, SocialEventType.RECONNECTION.value}


def courtesy_title(who: str) -> bool:
    """"Iqbal bhai" is a polite way to name a man, not the user's brother. "Chota bhai" is one."""
    return bool(re.fullmatch(r"(?!(?:my|mera|meri|chota|choti|bada|bade|badi) )\w+ (bhai(ya)?|didi|anna|akka)",
                             who.lower().strip()))


def relationship_named(who: str, text: str) -> Optional[str]:
    """The relationship in how the user names someone: "my sister Priya", "Priya, my sister", or "my sister". The same
    word elsewhere in the sentence is about somebody else ("Ravi's wife is lovely")."""
    who, text = who.lower().strip(), f" {text.lower()} "
    name = re.escape(who)
    for words, kind in _WORDS:
        if (not courtesy_title(who) and re.fullmatch(rf"(my |mera |meri )?(\w+ )?({words})", who)
                or re.search(rf"\bmy (\w+ ){{0,2}}?({words}),? {name}\b", text)
                or re.search(rf"\b{name}(,| is| was)? my (\w+ ){{0,2}}?({words})\b", text)):
            return kind.value
    return None


def mention(node: SocialNode, now: datetime) -> None:
    node.first_mentioned = node.first_mentioned or now
    node.last_mentioned, node.mention_count = now, node.mention_count + 1
    node.mentions = [*node.mentions, now][-_MENTIONS_KEPT:]


def feel_about(node: SocialNode, valence: float) -> None:
    """How they sounded talking about this one person; the change is the trend."""
    change = _VALENCE_STEP * (valence - node.relationship_valence)
    node.relationship_valence += change
    node.valence_trend += _TREND_STEP * (change - node.valence_trend)


def how_often(node: SocialNode, now: datetime) -> str:
    """How often they come up: daily, weekly, monthly, rarely, or unknown until there is enough to say."""
    if node.first_mentioned is None or now - node.first_mentioned < _LATELY / 2:
        return "unknown"
    days = {m.date() for m in node.mentions if now - m <= _LATELY}
    return "daily" if len(days) >= 15 else "weekly" if len(days) >= 3 else "monthly" if days else "rarely"


@dataclass(frozen=True)
class Standing:
    supports_them: bool = False
    open_conflict: Optional[SocialEvent] = None


def standing(events: Iterable[SocialEvent], now: datetime) -> Standing:
    """Read off what has happened with this one person."""
    events = sorted(events, key=lambda e: e.reported_timestamp)
    kinds = [e.event_type for e in events]
    kind = SocialEventType
    fights = [e for e in events if e.event_type == kind.CONFLICT_ONSET.value and not e.is_resolved
              and now - e.reported_timestamp <= _FIGHT_FADES]
    there = kinds.count(kind.SUPPORT_RECEIVED.value)
    return Standing(there >= 2 and there > kinds.count(kind.SUPPORT_WITHHELD.value), fights[-1] if fights else None)


def settles(event: SocialEvent) -> bool:
    """They made up, or are at least talking again."""
    return event.event_type in _MAKES_PEACE
