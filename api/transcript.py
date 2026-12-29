"""The conversation as the model sees it: read from the permanent message log, so a restart, a new
tab or a second device never makes Nova lose the thread."""
from __future__ import annotations

from datetime import datetime, timedelta

from api.clock import as_utc

VISIBLE_TURNS = 20
_CHARS = 7000
_USER_CHARS, _NOVA_CHARS = 1500, 700
_OLD_TURNS = 2                      # of a sitting that is over; its note and the memories carry the rest
_SITTING = timedelta(hours=3)


def _shown(app, ctx) -> list[tuple[dict, str]]:
    """The rows the model is shown, newest first, each with as much of its text as fits."""
    rows = [r for r in app.messages.history(VISIBLE_TURNS, ctx.until_row) if r["content"] and not r["redacted"]]
    if rows and ctx.now - as_utc(rows[0]["created_at"]) > _SITTING:
        rows = rows[:_OLD_TURNS]
    shown, used = [], 0
    for row in rows:
        text = row["content"][:_USER_CHARS if row["role"] == "user" else _NOVA_CHARS]
        used += len(text)
        if used > _CHARS and shown:
            break
        shown.append((row, text))
    return shown


def recent_history(app, ctx) -> list[dict]:
    """The latest exchanges, oldest first, as chat turns. Fewer of them once a sitting is over: the
    model treats history as the present, and yesterday's jokes are not the present."""
    return [{"role": "user" if row["role"] == "user" else "assistant", "content": text}
            for row, text in reversed(_shown(app, ctx))]


def seen_since(app, ctx) -> datetime:
    """When the oldest message still in front of the model was sent; anything older has to be looked up."""
    shown = _shown(app, ctx)
    return as_utc(shown[-1][0]["created_at"]) if shown else ctx.now


def earlier_lines(app, ctx, turns: int) -> str:
    """The same exchanges as plain lines, for the readers (classifier, keeper, crisis follow-up)."""
    return "\n".join(f"{'Them' if t['role'] == 'user' else 'Nova'}: {t['content'][:300]}"
                     for t in recent_history(app, ctx)[-turns:])
