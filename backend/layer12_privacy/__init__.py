"""Layer 12 — Privacy & Data Infrastructure.

What makes the promise of a private companion something you can check instead of something you are told.

    SC-1  encryption_manager.py    — key hierarchy + authenticated encryption for sync payloads
    SC-2  receipts.py              — signed proof that something was forgotten; the forgetting itself
                                     reaches across every store, so it lives in ``api/forgetting.py``
    SC-3  correction_interface.py  — the user's corrections: edit, anchor, downgrade, expire, confirm
    SC-4  sync_coordinator.py      — zero-knowledge encrypted deltas + per-type conflict resolution

Design commitments (architecture doc §12):
- The user's data is theirs: see all of it, correct it, take it with you, delete any of it, wipe it.
- Forgetting is real: the content goes, from every place it reached, and a receipt says so.
- Zero-knowledge sync: the server is a relay of opaque ciphertext; it never holds the key.

``encryption_manager`` implements authenticated encryption from stdlib primitives (PBKDF2-HMAC-SHA256,
HKDF, SHA-256 CTR, HMAC encrypt-then-MAC); AES-256-GCM drops in behind the same key hierarchy.
"""

from backend.layer12_privacy.correction_interface import apply_correction
from backend.layer12_privacy.encryption_manager import (
    DecryptionError,
    decrypt,
    derive_master_key,
    derive_session_key,
    encrypt,
    hkdf,
    reencrypt,
)
from backend.layer12_privacy.schemas import (
    MemoryCorrectionType,
    ResolvedOperation,
    SyncConfiguration,
    SyncDelta,
    SyncOperation,
)
from backend.layer12_privacy.sync_coordinator import SyncCoordinator, resolve_conflict

__all__ = [
    "DecryptionError", "MemoryCorrectionType", "ResolvedOperation", "SyncConfiguration",
    "SyncCoordinator", "SyncDelta", "SyncOperation", "apply_correction", "decrypt",
    "derive_master_key", "derive_session_key", "encrypt", "hkdf", "reencrypt", "resolve_conflict",
]
