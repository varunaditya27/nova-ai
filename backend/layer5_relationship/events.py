"""What happened between the user and someone, from plain wording. High precision on purpose: a missed event costs little,
a wrong one tells them they fought with a friend."""

from __future__ import annotations

import re
from datetime import datetime

from backend.layer5_relationship.schemas import SocialEvent, SocialEventType

_Kind = SocialEventType
# (kind, how it felt, what to call it when Nova noted nothing better, wordings)
_EVENTS = [
    (_Kind.CONFLICT_ONSET, -0.6, "You two fell out.", (
        r"(fight|argument|confrontation|disagreement|blow ?up) with", r"\bfought\b", r"\bfell out\b",
        r"\b(we had|had|got into) (a|another|this|the same|yet another) (\w+ )?(fight|disagreement|argument|row)\b",
        r"\b(angry at|upset with|furious with|not talking to|not speaking to|isn'?t talking to me)\b")),
    (_Kind.SUPPORT_WITHHELD, -0.6, "They weren't there when you needed them.", (
        r"\b(didn'?t|did not|wouldn'?t|never) (support|help|show up|check in|even ask|stand up for me)\b",
        r"\b(was not|wasn'?t|weren'?t|isn'?t) there for me\b", r"\blet me down\b")),
    (_Kind.BOUNDARY_VIOLATION, -0.6, "They crossed a line.", (
        r"\b(crossed a line|overstepped|went through my (phone|messages|things|stuff|room))\b",
        r"\b(didn'?t respect|ignored) my\b", r"\b(pressured|guilted|guilt[- ]tripped|manipulated) me\b")),
    (_Kind.RECONNECTION, 0.5, "You got back in touch.", (
        r"\bwe (caught up|reconnected|talked again|met up)\b", r"\breconnected\b",
        r"\b(texted|called|reached out)( to)?( me)? (after|again)\b")),
    (_Kind.USER_SET_BOUNDARY, 0.4, "You set a boundary.", (
        r"\b(set|put) (a |my )?(boundary|boundaries|limit)\b", r"\bmade it clear\b", r"\b(i )?(finally )?said no to\b")),
    (_Kind.SUPPORT_RECEIVED, 0.6, "They were there for you.", (
        r"\b(was|were|has been|is always|been) there for me\b", r"\b(showed up|stuck around|stood up) for me\b",
        r"\b(supported|helped) me\b", r"\bstayed up with me\b")),
    (_Kind.CONFLICT_RESOLUTION, 0.5, "You two made up.", (
        r"\b(made up|worked it out|patched (things|it) up|sorted it out|talked it out|resolved (it|things))\b",
        r"\b(we'?re|we are) (good|okay|ok|fine) (again|now)\b", r"\b(apologi[sz]ed|said sorry)\b")),
    (_Kind.USER_AVOIDED_CONFLICT, -0.2, "You let it go rather than say it.", (
        r"\bi (just |only )?(kept quiet|stayed quiet|said nothing|let it (go|slide)|swallowed it)\b",
        r"\bi (didn'?t|did not) (say anything|bring it up|tell (him|her|them))\b")),
]
_DENIED = re.compile(r"\b(didn'?t|don'?t|never|not|haven'?t|without|no longer)( \w+)? $")


def detect(text: str) -> list[SocialEventType]:
    low = text.lower().replace("’", "'")
    return [kind for kind, _, _, wordings in _EVENTS
            if any(not _DENIED.search(low[:m.start()]) for w in wordings for m in re.finditer(w, low))]


def extract_events(text: str, *, person_id: str, note: str, intensity: float, now: datetime,
                   source_message_id: str) -> list[SocialEvent]:
    """``note``: what Nova wrote down about this person from the same message; it says what the fight was about."""
    found = detect(text)
    return [SocialEvent(person_id=person_id, source_message_id=source_message_id, event_type=kind.value,
                        summary=note or plain, event_valence=felt, emotional_intensity=intensity, reported_timestamp=now)
            for kind, felt, plain, _ in _EVENTS if kind in found]


PLAIN = {plain for _, _, plain, _ in _EVENTS}
