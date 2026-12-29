"""The record of having acted: append-only, and tamper-evident because each entry's hash covers the one before it.

It says when and how serious. It never says what was said: only a digest of that is kept."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Optional

from backend.layer11_safety.schemas import SafetyRecordEntry


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class SafetyRecord:
    GENESIS = "0" * 64

    def __init__(self, user_id: str) -> None:
        self.user_id = user_id
        self.entries: list[SafetyRecordEntry] = []

    @staticmethod
    def _chain_hash(entry: SafetyRecordEntry) -> str:
        payload = "|".join([
            entry.entry_id,
            entry.timestamp.isoformat() if entry.timestamp else "",
            entry.entry_type, entry.detail, str(entry.tier),
            str(entry.session_id), entry.content_hash, entry.previous_entry_hash,
        ])
        return _sha256(payload)

    def append(
        self, entry_type: str, detail: str = "", tier: Optional[str] = None,
        session_id: Optional[str] = None, content: str = "", now: Optional[datetime] = None,
    ) -> SafetyRecordEntry:
        """Append an entry, linking it into the tamper-evident chain."""
        previous = self.entries[-1].chain_hash if self.entries else self.GENESIS
        entry = SafetyRecordEntry(
            entry_type=entry_type, detail=detail, tier=tier, session_id=session_id,
            content_hash=_sha256(content), previous_entry_hash=previous,
            timestamp=now or datetime.now(timezone.utc))
        entry.chain_hash = self._chain_hash(entry)
        self.entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        """Recompute the chain and confirm no entry has been altered."""
        previous = self.GENESIS
        for entry in self.entries:
            if entry.previous_entry_hash != previous:
                return False
            if entry.chain_hash != self._chain_hash(entry):
                return False
            previous = entry.chain_hash
        return True
