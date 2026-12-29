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

from .keeper_checks import (
    ABOUT_NOVA,
    ABOUT_THEM,
    HYPOTHETICAL,
    TWO_FACTS,
    a_request_about_talking,
    asked_of_nova,
    closes,
    introduced,
    name_in,
    only_asking,
    own_name,
    says_what_helps,
    stems,
    without_examples,
    worth_reading,
)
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


def _is_true(value) -> bool:
    return value is True or str(value).strip().lower() in {"true", "yes", "1"}


def _unit(value, scale: float, default: float) -> float:
    try:
        return max(0.0, min(1.0, float(value) / scale))
    except (TypeError, ValueError):
        return default


_SMALL = 2                   # of 5: worth finding again, not worth bringing up
_A_REQUEST = re.compile(r"(the user )?(asked|asks|wants? to know|requested|requests|wondered|is asking|said (hi|hello|thanks))\b", re.IGNORECASE)
def parse_notes(data: dict, known: dict[str, str], message: str, before: str = "") -> KeeperNotes:
    """Validate the model's JSON. Ids that were never offered are dropped, never guessed at."""
    heard = f"{before} {message}".lower()
    data = {key: without_examples(value, stems(heard)) for key, value in data.items()}

    def mentioned(name) -> bool:
        return any(w in heard for w in str(name).lower().split() if len(w) > 1)

    def really_changed(c) -> bool:
        return (c["id"] in known and c["id"].startswith("F")
                and bool(stems(f"{message} {c.get('now') or ''}") & stems(known[c["id"]])))

    def ids(value, prefix):
        return [c["id"] for c in _dicts(value, "id") if c["id"] in known
                and c["id"].startswith(prefix) and closes(c, known[c["id"]], message)]

    already = [stems(text) for text in known.values()]

    def is_new(text) -> bool:           # a note that adds no word to a known one is an echo of it
        said = stems(str(text))
        return not any(said <= item for item in already) if said else True

    def unfiled(news: str) -> bool:
        """Nothing else in the notes says it, so without this it would be lost."""
        if not news or _A_REQUEST.match(news) or HYPOTHETICAL.search(message) or not is_new(news):
            return False
        filed = stems(json.dumps({k: v for k, v in data.items() if k not in ("news", "ended", "answered")}))
        return len(stems(news) - filed) >= max(1, len(stems(news)) // 3)

    changed = [(c["id"], str(c["now"]).strip()[:300] if c.get("now") else None)
               for c in _dicts(data.get("changed"), "id") if really_changed(c)]
    said_again = [i for i, text in known.items() if i.startswith("F") and i not in dict(changed) and stems(message) & stems(text)
                  and any(stems(f) and stems(f) <= stems(text) for f in _texts(data.get("facts")))]
    about_the_world = message.rstrip().endswith("?") and not ABOUT_THEM.search(message)
    facts = [] if about_the_world else [part for f in _texts(data.get("facts")) if not ABOUT_NOVA.search(f) for part in TWO_FACTS.split(f)]
    follow = _dicts(data.get("follow_up"), "about", 1)
    follow_date = _iso_date(follow[0].get("date")) if follow else None
    moment = _dicts(data.get("moment"), "summary", 1)
    event = _dicts(data.get("life_event"), "title", 1)
    news = " ".join(_texts(data.get("news"), 1))
    if a_request_about_talking(message):
        moment = []
    elif not moment and len(message.split()) > 2 and unfiled(news):   # not "rough shift"
        moment = [{"summary": news, "importance": _SMALL}]
    return KeeperNotes(
        facts=[f for f in facts if is_new(f) and not HYPOTHETICAL.search(message)],
        changed=changed, confirmed=said_again,
        name=own_name(str(data.get("name") or "").strip()[:60] or name_in(_texts(data.get("facts")))
                      or introduced([str(p["name"]).strip() for p in data.get("people") or []
                                     if isinstance(p, dict) and p.get("name")], message), message, before),
        people=[{"name": str(p["name"]).strip()[:60], "note": str(p.get("note") or "").strip()[:200],
                 "relationship": rel if (rel := str(p.get("relationship") or "").lower()) in RELATIONSHIPS
                 else ""} for p in _dicts(data.get("people"), "name") if mentioned(p["name"])],
        helps=_texts(data.get("helps"), 3) if says_what_helps(message) else [],
        upsets=(_texts(data.get("upsets"), 3) if says_what_helps(message) else []) or asked_of_nova(message),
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
    if not worth_reading(message) or only_asking(message):
        return KeeperNotes()
    data = json.loads(complete_fn(system_prompt(), example_turns(),
                                  build_prompt(message, known=known, calendar=calendar, before=before)))
    return parse_notes(data, known, message, before) if isinstance(data, dict) else KeeperNotes()
