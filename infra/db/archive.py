"""Everything the database holds about the user, out and back in (Layer 12).

Driven by the ORM's own tables, so a table added later is exported, restored and wiped without anyone
having to remember it."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, delete, func, insert, select

import infra.db.models  # noqa: F401  — registers every table
from infra.db.base import Base
from infra.db.engine import session_scope

FORMAT = "nova-export/1"


class NotEmpty(RuntimeError):
    """Restoring over an existing life would merge two of them."""


def _tables():
    return Base.metadata.sorted_tables


def export_all(session_factory) -> dict:
    with session_scope(session_factory) as s:
        return {"format": FORMAT, "tables": {
            t.name: [{k: v.isoformat() if isinstance(v, datetime) else v for k, v in row.items() if k != "id"}
                     for row in s.execute(select(t).order_by(t.c.id)).mappings()] for t in _tables()}}


def wipe_all(session_factory) -> dict[str, int]:
    with session_scope(session_factory) as s:
        return {t.name: s.execute(delete(t)).rowcount for t in reversed(_tables())}


def restore_all(session_factory, archive: dict) -> dict[str, int]:
    if archive.get("format") != FORMAT:
        raise ValueError("this is not a Nova export")
    with session_scope(session_factory) as s:
        messages = Base.metadata.tables["conversation_message"]
        if s.execute(select(func.count()).select_from(messages)).scalar():
            raise NotEmpty
        restored = {}
        for table in _tables():
            moments = {c.name for c in table.columns if isinstance(c.type, DateTime)}
            rows = [{k: datetime.fromisoformat(v) if k in moments and v else v for k, v in row.items()
                     if k in table.c} for row in archive["tables"].get(table.name, [])]
            s.execute(delete(table))
            if rows:
                s.execute(insert(table), rows)
            restored[table.name] = len(rows)
        return {name: n for name, n in restored.items() if n}
