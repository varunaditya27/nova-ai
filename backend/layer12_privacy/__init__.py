"""Layer 12 — what makes the promise of a private companion something you can check instead of something you are told.

    SC-1  infra/locked_copy.py      a copy of everything that only their passphrase opens
    SC-2  receipts.py               signed proof that something was forgotten; the forgetting itself reaches across
                                    every store, so it lives in ``api/forgetting.py``
    SC-3  correction_interface.py   the user's corrections: edit, anchor, downgrade, expire

- The user's data is theirs: see all of it, correct it, take it with you, delete any of it, wipe it.
- Forgetting is real: the content goes, from every place it reached, and a receipt says so."""

from backend.layer12_privacy.correction_interface import CorrectionError, MemoryCorrectionType, apply_correction

__all__ = ["CorrectionError", "MemoryCorrectionType", "apply_correction"]
