"""Nova's note of each sitting: what the two of them talked about and what was left open.

Moments and facts say what is true about somebody. This says where the conversation stands, which is what makes
the next one a continuation. A sitting gets its note once it is over; a long one gets it while it runs, because
the model only sees the last stretch of it."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Optional

from api.session_resolver import DEFAULT_GAP_MINUTES
from api.transcript import VISIBLE_TURNS
from backend.layer2_memory.keeper import worth_reading

_WORTH_A_NOTE = 40                   # characters of theirs that say something; "he passed away on friday" is two messages
_BEHIND = 10                         # rows that slid out of view before the running note is brought up to date
_LOOK_BACK = timedelta(days=4)       # the computer may have been off
_CHARS = 7000
_SYSTEM = """You keep a private log of the conversations between Nova (an AI companion) and one person. Write the log entry for this one.
One to three plain sentences, past tense, no headings and no greeting. Say what they talked about, with the names and specifics that matter, what the person decided or felt, and what was left open. Say "they" for the person. Do not praise, advise or guess.

Example: They were worn out after the lab exam, mostly because question 4 was on a topic Prof. Iyer had skipped. Nova explained deadlocks with a two-forks example and it clicked. They still haven't told their brother about switching branches."""


def _lines(rows: list[dict]) -> list[str]:
    """The exchange, without what was forgotten and without a crisis, which is not material for a log."""
    lines = []
    for n, row in enumerate(rows):
        answer = rows[n + 1] if n + 1 < len(rows) else row
        if row["redacted"] or row["crisis_active"] or (row["role"] == "user" and answer["crisis_active"]):
            continue
        lines.append(f"{'Them' if row['role'] == 'user' else 'Nova'}: {row['content'][:500]}")
    return lines


def _said_something(rows: list[dict]) -> bool:
    theirs = [r["content"] for r in rows if r["role"] == "user" and not r["redacted"] and worth_reading(r["content"])]
    return sum(map(len, theirs)) >= _WORTH_A_NOTE


def write_note(app, key: str, rows: list[dict], so_far: str = "") -> None:
    lines = _lines(rows)
    if not lines:
        return
    before = (f"The log entry so far: {so_far}\nRewrite it to cover this as well, in at most four sentences.\n\n"
              if so_far else "")
    app.sittings.write(key, app.write_text(_SYSTEM, before + "\n".join(lines)[-_CHARS:], max_tokens=170).strip(),
                       rows[-1]["row_id"])


def catch_up(app, ctx) -> None:
    """During a long sitting: note what has slid out of the model's view."""
    sitting = app.sittings.get(ctx.session_id)
    if sitting is None or sitting.turns * 2 < VISIBLE_TURNS + _BEHIND:
        return
    rows = app.messages.in_sitting(ctx.session_id, after=sitting.noted_through)[:-VISIBLE_TURNS]
    if len(rows) >= _BEHIND:
        write_note(app, sitting.key, rows, sitting.note)


def run(app, now: Optional[datetime] = None) -> dict:
    """The job: every sitting that is over and not fully noted."""
    now = now or datetime.now(UTC)
    over = now - timedelta(minutes=app.setting("system", "session_gap_minutes", DEFAULT_GAP_MINUTES))
    written = 0
    for sitting in app.sittings.ended_since(over - _LOOK_BACK, over):
        rows = app.messages.in_sitting(sitting.key, after=sitting.noted_through)
        if _said_something(rows):
            write_note(app, sitting.key, rows, sitting.note)
            written += 1
    return {"noted": written}
