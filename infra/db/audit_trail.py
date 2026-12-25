"""The memory audit trail in Postgres: a SHA-256 hash chain in the ``memory_audit`` table (Layer 2 SC-8)."""
from __future__ import annotations

import threading

import infra.db.models as m
from backend.layer2_memory.audit_trail import GENESIS_HASH, compute_event_hash
from backend.layer2_memory.schemas import AuditEvent
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


def _event_type_value(event: AuditEvent) -> str:
    et = event.event_type
    return et.value if hasattr(et, "value") else str(et)


_APPENDING = threading.Lock()         # jobs, the post-turn worker and requests all write here


class PostgresAuditTrail:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def _head(self, s) -> str:
        row = (s.query(m.MemoryAudit).filter_by(user_id=self._user_id)
               .order_by(m.MemoryAudit.id.desc()).first())
        return row.entry_hash if row else GENESIS_HASH

    def append(self, event: AuditEvent) -> AuditEvent:
        """Seal an event to the one before it. It is hashed in the form it will be read back in: an id
        that changes shape on the way through JSON would otherwise look like tampering for ever."""
        event = from_jsonable(AuditEvent, to_jsonable(event))
        event.user_id = event.user_id or self._user_id
        with _APPENDING, session_scope(self._sf) as s:
            event.prev_event_hash = self._head(s)
            event.content_hash = compute_event_hash(event)
            s.add(m.MemoryAudit(
                user_id=self._user_id, entry_hash=event.content_hash,
                prev_hash=event.prev_event_hash, event_type=_event_type_value(event),
                payload=to_jsonable(event)))
        return event

    def verify(self) -> bool:
        with session_scope(self._sf) as s:
            payloads = [r.payload for r in
                        s.query(m.MemoryAudit).filter_by(user_id=self._user_id)
                        .order_by(m.MemoryAudit.id.asc()).all()]
        prev = GENESIS_HASH
        for p in payloads:
            event = from_jsonable(AuditEvent, p)
            if event.prev_event_hash != prev or event.content_hash != compute_event_hash(event):
                return False
            prev = event.content_hash
        return True
