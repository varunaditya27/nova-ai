"""How the Keeper's notes are worded, so that they still make sense in a year."""
from __future__ import annotations

import re
from datetime import date

from api.when import anchored, day_named


def in_plain_words(notes, message: str, today: date, name: str) -> None:
    """Real dates for "friday" and "last night", and a person for "the user"."""
    def they(match: re.Match) -> str:
        if name:
            return name + (match[1] or "")
        return "their" if match[1] else "they" if match.start() == 0 else "them"

    def fix(text: str) -> str:
        if "the user" not in message.lower():               # theirs, when they are talking about software
            text = re.sub(r"\bthe user('s)?\b", they, text, flags=re.IGNORECASE)
        return anchored(text[:1].upper() + text[1:], today, said=message)

    notes.facts = [fix(f) for f in notes.facts]
    notes.changed = [(i, fix(now) if now else None) for i, now in notes.changed]
    for person in notes.people:
        person["note"] = fix(person["note"])
    for situation in notes.ongoing:
        situation["what"] = fix(situation["what"])
    if notes.moment:
        notes.moment["summary"] = fix(notes.moment["summary"])


def coming_up(notes, message: str, today: date) -> dict | None:
    """The one dated thing ahead to ask about later. The day is read from their words, not the model's."""
    day = day_named(message, today)
    day = day if day and day >= today else None                  # what they told about already happened
    if notes.follow_up:
        about, when = notes.follow_up["about"], day or notes.follow_up["date"]
    elif notes.ongoing and day:
        about, when = notes.ongoing[0]["what"], day
    else:
        return None
    return {"about": anchored(about, today, said=message), "date": when} if when >= today else None
