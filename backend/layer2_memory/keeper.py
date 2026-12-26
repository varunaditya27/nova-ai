"""The Keeper — what a turn leaves behind.

One post-turn model call reads the exchange next to what is already known and returns everything
worth keeping: new facts, facts that changed, people, ongoing situations that began or ended, open
threads and their answers, a moment worth remembering, a life event. It replaced five separate
extractors (world model, people, thread, life event, summary) that each saw the bare message, so
none could tell a new fact from an old one, and nothing ever ended.

Pure: prompt in, ``KeeperNotes`` out. ``api/writers/keeping.py`` stores the result.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .keeper_prompt import LIFE_EVENT_KINDS, RELATIONSHIPS, build_prompt, example_turns, system_prompt


@dataclass
class KeeperNotes:
    facts: list[str] = field(default_factory=list)
    changed: list[tuple[str, Optional[str]]] = field(default_factory=list)   # (id, new text | None)
    confirmed: list[str] = field(default_factory=list)     # ids of facts they said again
    name: str = ""
    people: list[dict] = field(default_factory=list)       # name, relationship, note
    helps: list[str] = field(default_factory=list)
    upsets: list[str] = field(default_factory=list)
    ongoing: list[dict] = field(default_factory=list)      # what, stressful
    ended: list[str] = field(default_factory=list)
    follow_up: Optional[dict] = None                       # about, date
    answered: list[str] = field(default_factory=list)
    moment: Optional[dict] = None                          # summary, topics, importance 0..1
    life_event: Optional[dict] = None                      # title, kind


# Acknowledgements carry nothing to keep; skipping them saves a model call on the shortest turns.
_NOTHING = re.compile(r"^\W*((ok(ay)?|k|kk|ya+|yea?h?|yep|no+|nope|haha+|lol|hmm+|thanks?( you)?|thx|hi+|hey+|"
                      r"hello|bye|good ?(night|morning|evening)|gn|gm|cool|nice|sure|true|same|wow|haan?|"
                      r"accha|theek hai|nova)\W*){1,3}$", re.IGNORECASE)


_NAME = re.compile(r"\b(i'?m|i am|my name is|my name'?s|call me|mera naam|this is) [a-z]{2,}", re.IGNORECASE)


def introduces_themself(message: str) -> bool:
    """A cheap same-turn check, so onboarding never asks for a name in reply to being given one."""
    return bool(_NAME.search(message.replace("’", "'")))


def _own_name(name: str, message: str, before: str) -> str:
    """The name, if they said it is theirs. "Thinking of calling it Chirag" is not that, and once believed it named them
    in every note."""
    first = re.escape(name.split()[0]) if name.split() else ""
    said = rf"\b(i'?m|i am|this is|call me|(my )?name('?s| is)?|naam( hai)?) (just |actually )?{first}\b|\b{first} here\b"
    asked = re.search(r"\b(call you|your name)\b[^\n]*\Z", before.rsplit("\nThem:", 1)[0], re.IGNORECASE)
    if first and (re.search(said, message.replace("\u2019", "'"), re.IGNORECASE)
                  or asked and re.search(rf"\b{first}\b", message, re.IGNORECASE)):
        return name
    return ""


def worth_reading(message: str) -> bool:
    return bool(message.strip()) and not _NOTHING.match(message)


def _texts(value, limit: int = 6) -> list[str]:
    items = value if isinstance(value, list) else [value] if value else []
    return [str(v).strip()[:300] for v in items if isinstance(v, (str, int)) and str(v).strip()][:limit]


def _dicts(value, key: str, limit: int = 6) -> list[dict]:
    items = value if isinstance(value, list) else [value] if isinstance(value, dict) else []
    return [d for d in items if isinstance(d, dict) and str(d.get(key) or "").strip()][:limit]


def _iso_date(value) -> Optional[date]:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _stems(text: str) -> set[str]:
    return {w[:4] for w in re.findall(r"\w{4,}", (text or "").lower())}


def _closes(entry: dict, item_text: str, message: str) -> bool:
    """Whether the message really closes ``item_text``. Models over-report closure, so the quote has
    to be the user's own words and the message has to mention the thing by name."""
    quote = re.findall(r"\w+", str(entry.get("quote") or "").lower())
    spoken = set(re.findall(r"\w+", message.lower()))
    return (len(quote) >= 2 and sum(w in spoken for w in quote) >= 0.75 * len(quote)
            and bool(_stems(message) & _stems(item_text)))


def _is_true(value) -> bool:
    return value is True or str(value).strip().lower() in {"true", "yes", "1"}


def _unit(value, scale: float, default: float) -> float:
    try:
        return max(0.0, min(1.0, float(value) / scale))
    except (TypeError, ValueError):
        return default


_SMALL = 2                   # of 5: worth finding again, not worth bringing up
_A_REQUEST = re.compile(r"(the user )?(asked|asks|wants? to know|requested|requests|wondered|is asking|said (hi|hello|thanks))\b", re.IGNORECASE)
# "Is 7B enough for a chatbot?" asks about the world. It is not an interest in chatbots.
_ABOUT_THEM = re.compile(r"\b(i|i'?m|i'?ve|i'?d|me|my|mine|we|our|us|mera|meri|main|mujhe)\b", re.IGNORECASE)
_ABOUT_NOVA = re.compile(r"\b(new to|using|trying|talking to) (nova|the app)\b", re.IGNORECASE)
# "Studies in Mysuru, lives in the hostel": as one sentence, moving out of the hostel would change neither or both.
_TWO_FACTS = re.compile(r"(?:,(?: and)?| and|;) (?=(?:lives?|living|works?|working|stud(?:ies|ying)|is allergic)\b)", re.IGNORECASE)
_HYPOTHETICAL = re.compile(r"\bif (i|we)('?d| ever| win| won| were| had| become| became)\b", re.IGNORECASE)


def parse_notes(data: dict, known: dict[str, str], message: str, before: str = "") -> KeeperNotes:
    """Validate the model's JSON. Ids that were never offered are dropped, never guessed at."""
    heard = f"{before} {message}".lower()

    def mentioned(name) -> bool:
        return any(w in heard for w in str(name).lower().split() if len(w) > 1)

    def really_changed(c) -> bool:
        return (c["id"] in known and c["id"].startswith("F")
                and bool(_stems(f"{message} {c.get('now') or ''}") & _stems(known[c["id"]])))

    def ids(value, prefix):
        return [c["id"] for c in _dicts(value, "id") if c["id"] in known
                and c["id"].startswith(prefix) and _closes(c, known[c["id"]], message)]

    already = [_stems(text) for text in known.values()]

    def is_new(text) -> bool:           # a note that adds no word to a known one is an echo of it
        stems = _stems(str(text))
        return not any(stems <= item for item in already) if stems else True

    def unfiled(news: str) -> bool:
        """Nothing else in the notes says it, so without this it would be lost."""
        if not news or _A_REQUEST.match(news) or _HYPOTHETICAL.search(message) or not is_new(news):
            return False
        filed = _stems(json.dumps({k: v for k, v in data.items() if k not in ("news", "ended", "answered")}))
        return len(_stems(news) - filed) >= max(1, len(_stems(news)) // 3)

    changed = [(c["id"], str(c["now"]).strip()[:300] if c.get("now") else None)
               for c in _dicts(data.get("changed"), "id") if really_changed(c)]
    said_again = [i for i, text in known.items() if i.startswith("F") and i not in dict(changed) and _stems(message) & _stems(text)
                  and any(_stems(f) and _stems(f) <= _stems(text) for f in _texts(data.get("facts")))]
    only_asking = message.rstrip().endswith("?") and not _ABOUT_THEM.search(message)
    facts = [] if only_asking else [part for f in _texts(data.get("facts")) if not _ABOUT_NOVA.search(f) for part in _TWO_FACTS.split(f)]
    follow = _dicts(data.get("follow_up"), "about", 1)
    follow_date = _iso_date(follow[0].get("date")) if follow else None
    moment = _dicts(data.get("moment"), "summary", 1)
    event = _dicts(data.get("life_event"), "title", 1)
    news = " ".join(_texts(data.get("news"), 1))
    if not moment and unfiled(news):
        moment = [{"summary": news, "importance": _SMALL}]
    return KeeperNotes(
        facts=[f for f in facts if is_new(f) and not _HYPOTHETICAL.search(message)],
        changed=changed, confirmed=said_again,
        name=_own_name(str(data.get("name") or "").strip()[:60], message, before),
        people=[{"name": str(p["name"]).strip()[:60], "note": str(p.get("note") or "").strip()[:200],
                 "relationship": rel if (rel := str(p.get("relationship") or "").lower()) in RELATIONSHIPS
                 else ""} for p in _dicts(data.get("people"), "name") if mentioned(p["name"])],
        helps=_texts(data.get("helps"), 3), upsets=_texts(data.get("upsets"), 3),
        ongoing=[{"what": str(o["what"]).strip()[:200], "stressful": _is_true(o.get("stressful"))}
                 for o in _dicts(data.get("ongoing"), "what", 3) if is_new(o["what"])],
        ended=ids(data.get("ended"), "S"),
        follow_up={"about": str(follow[0]["about"]).strip()[:200], "date": follow_date} if follow_date else None,
        answered=ids(data.get("answered"), "T"),
        moment={"summary": str(moment[0]["summary"]).strip()[:500],
                "topics": [t.lower() for t in _texts(moment[0].get("topics"), 3)],
                "importance": _unit(moment[0].get("importance"), 5.0, 0.6)} if moment else None,
        life_event={"title": str(event[0]["title"]).strip()[:120], "kind": event[0].get("kind")}
        if event and event[0].get("kind") in LIFE_EVENT_KINDS else None)


def read_turn(message: str, *, known: dict[str, str], calendar: str, before: str,
              complete_fn: Callable[[str, list, str], str]) -> KeeperNotes:
    """Notes for one turn. ``complete_fn(system, history, prompt)`` returns JSON; bad JSON raises."""
    if not worth_reading(message):
        return KeeperNotes()
    data = json.loads(complete_fn(system_prompt(), example_turns(),
                                  build_prompt(message, known=known, calendar=calendar, before=before)))
    return parse_notes(data, known, message, before) if isinstance(data, dict) else KeeperNotes()
