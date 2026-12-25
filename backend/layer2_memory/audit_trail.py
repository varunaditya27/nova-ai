"""SC-8 · Memory Audit Trail (architecture doc §10).

The complete, tamper-evident log of every memory lifecycle event (SHA-256 hash chain). It is
the trust foundation: the user can always see why a memory exists, was recalled, or was deleted.
"""

from __future__ import annotations

import hashlib

from .schemas import AuditEvent

# Hash that precedes the first event in a chain.
GENESIS_HASH = "0" * 64


def compute_event_hash(event: AuditEvent) -> str:
    """SHA-256 over the event's content + the previous event's hash (chain integrity)."""
    payload = "|".join(
        [
            str(event.event_type.value if hasattr(event.event_type, "value") else event.event_type),
            str(event.memory_id),
            str(event.session_id),
            str(event.timestamp),
            event.reason,
            str(event.score_at_event),
            str(event.prior_value),
            str(event.new_value),
            event.triggered_by,
            event.prev_event_hash,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


_compute_hash = compute_event_hash  # backward-compatible internal alias


class AuditTrail:
    """Append-only, tamper-evident event log (§10.2)."""

    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def append(self, event: AuditEvent) -> AuditEvent:
        event.prev_event_hash = self.events[-1].content_hash if self.events else GENESIS_HASH
        event.content_hash = _compute_hash(event)
        self.events.append(event)
        return event

    def verify(self) -> bool:
        """Recompute the chain; any past-event mutation invalidates subsequent hashes (§10.2)."""
        prev = GENESIS_HASH
        for event in self.events:
            if event.prev_event_hash != prev:
                return False
            if event.content_hash != _compute_hash(event):
                return False
            prev = event.content_hash
        return True
