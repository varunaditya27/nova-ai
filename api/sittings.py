"""Nova's note of each sitting: what the two of them talked about and what was left open.

Moments and facts say what is true about somebody. This says where the conversation stands, which is what makes
the next one a continuation. A sitting gets its note once it is over; a long one gets it while it runs, because
the model only sees the last stretch of it."""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from typing import Optional

from api.session_resolver import DEFAULT_GAP_MINUTES
from api.transcript import VISIBLE_TURNS
from backend.layer2_memory.keeper_checks import worth_reading
from infra.db.message_search import telling_words

_WORTH_A_NOTE = 40                   # characters of theirs that say something; "he passed away on friday" is two messages
_BEHIND = 10                         # rows that slid out of view before the running note is brought up to date
_LOOK_BACK = timedelta(days=4)       # the computer may have been off
_CHARS = 7000
_LONGEST = 600
_HER_QUESTION = re.compile(r"(how|what|why) they\b", re.IGNORECASE)
_ABOUT_WHOM = re.compile(r"Them: (?:\S+ ){0,3}(he|she|him|her|his|hers|it|they|them|that)\b", re.IGNORECASE)   # as they begin
_SYSTEM = """You keep a private log of the conversations between Nova (an AI companion) and one person. Return JSON only:
{"about": one or two plain sentences in the past tense: what they told Nova, with the names and specifics, and what they decided or felt,
 "open": the one thing they themselves said is undecided, unfinished or still to come, or null; a question Nova asked is not that}
Only what is in this conversation; most have nothing open. What Nova suggested counts only if they took it up. Say "they" for the person."""
# As earlier turns. Quoted in the instruction, a detail of the example ("hadn't told their brother") turned up in real entries, and
# asked in one breath for what was left open, the model always found something.
_EXAMPLES = (
    ("Them: my cousin Divya is in surgery right now, I'm in the waiting room\nNova: Which hospital?\n"
     "Them: St Johns. she basically grew up in our house\nNova: Then she's more of a sister. Is anyone with you?",
     {"about": "Their cousin Divya was in surgery at St Johns and they were in the waiting room. She practically grew up in "
               "their house.", "open": "How Divya's surgery went"}),
    ("Them: we got a dog!! his name is Pixel\nNova: Pixel! Has he broken anything yet?\nThem: ate my left shoe lol\n"
     "Nova: Rude. How are you dealing with him at night?",
     {"about": "They got a dog called Pixel, who had already eaten one of their shoes.", "open": None}),
    ("Them: I can't decide between the Pune offer and staying\nNova: What does Pune have that staying doesn't?\n"
     "Them: money. but my band is here. I have to tell them by friday",
     {"about": "They were torn between a job offer in Pune, which paid more, and staying where their band is.",
      "open": "They have to answer the Pune offer by Friday"}),
)


def _lines(rows: list[dict]) -> list[str]:
    """The exchange, without what was forgotten and without a crisis, which is not material for a log."""
    lines = []
    for n, row in enumerate(rows):
        answer = rows[n + 1] if n + 1 < len(rows) else row
        if row["redacted"] or row["crisis_active"] or (row["role"] == "user" and answer["left_alone"]):
            continue
        lines.append(f"{'Them' if row['role'] == 'user' else 'Nova'}: {row['content'][:500]}")
    return lines


def _said_something(rows: list[dict]) -> bool:
    theirs = [r["content"] for r in rows if r["role"] == "user" and not r["redacted"] and worth_reading(r["content"])]
    return sum(map(len, theirs)) >= _WORTH_A_NOTE


def _theirs(still: str, theirs: str, hers: str) -> bool:
    words = telling_words(still)
    return any(w in theirs for w in words) and not any(w in hers and w not in theirs for w in words)


def _entry(data, theirs: str, hers: str, before: str = "") -> str:
    """What the entry before it already said is not said again: it happened then. What is still open is only believed when it is about something they said, and not Nova's own question to them ("how they
    are coping", "their favourite recipe") handed back."""
    about, still = (str(data.get(k) or "").strip() for k in ("about", "open")) if isinstance(data, dict) else ("", "")
    about = " ".join(s for s in re.split(r"(?<=[.!?])\s+", about) if s not in before)
    if still and not _HER_QUESTION.match(still) and _theirs(still, theirs.lower(), hers.lower()):
        about = f"{about.rstrip('.')}. Still open: {still.rstrip('.')}."
    return about[:_LONGEST]


def write_note(app, sitting, rows: list[dict]) -> bool:
    lines = _lines(rows)
    if not any(line.startswith("Them") for line in lines):
        return False
    opening = next((line for line in lines if line.startswith("Them")), "")
    last = app.sittings.noted(end=sitting.began, but=sitting.key, limit=1) if _ABOUT_WHOM.match(opening) else []
    before = (f"The entry for this conversation so far: {sitting.note}\nWrite it again to cover this as well.\n\n" if sitting.note
              else f"The entry before this one, to know who is meant: {last[0].note}\n\n" if last else "")
    shown = [turn for said, entry in _EXAMPLES for turn in (
        {"role": "user", "content": said}, {"role": "assistant", "content": json.dumps(entry)})]
    theirs = "\n".join([sitting.note, *(line for line in lines if line.startswith("Them"))])
    hers = "\n".join(line for line in lines if line.startswith("Nova"))
    while lines[-1].startswith("Nova"):                     # nobody answered that, and it kept turning up as something they did
        lines.pop()
    try:
        entry = json.loads(app.read_json(_SYSTEM, shown, before + "\n".join(lines)[-_CHARS:]))
    except ValueError:                                      # not JSON this time; the next run asks again
        return False
    app.sittings.write(sitting.key, _entry(entry, theirs, hers, "" if sitting.note or not last else last[0].note), rows[-1]["row_id"])
    return True


def catch_up(app, ctx) -> None:
    """During a long sitting: note what has slid out of the model's view."""
    sitting = app.sittings.get(ctx.session_id)
    if sitting is None or sitting.turns * 2 < VISIBLE_TURNS + _BEHIND:
        return
    rows = app.messages.in_sitting(ctx.session_id, after=sitting.noted_through)[:-VISIBLE_TURNS]
    if len(rows) >= _BEHIND:
        write_note(app, sitting, rows)


def run(app, now: Optional[datetime] = None) -> dict:
    """The job: every sitting that is over and not fully noted."""
    now = now or datetime.now(UTC)
    over = now - timedelta(minutes=app.setting("system", "session_gap_minutes", DEFAULT_GAP_MINUTES))
    written = 0
    for sitting in app.sittings.to_note(over - _LOOK_BACK, over):
        rows = app.messages.in_sitting(sitting.key, after=sitting.noted_through)
        if _said_something(rows):
            written += write_note(app, sitting, rows)
        elif sitting.noted_through < 0:                     # nothing is left of it
            app.sittings.write(sitting.key, "", 0)
    return {"noted": written}
