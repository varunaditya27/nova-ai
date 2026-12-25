"""SC-2 — Receipts: proof that something was forgotten, checkable later (architecture doc §4).

A receipt says what kind of thing was removed, when, and how many places it was removed from. It never
says what it was. It is signed (HMAC-SHA256) with a key made for this installation, so a receipt that
verifies was issued here and has not been edited.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime
from pathlib import Path
from typing import Optional

_KEY_FILE = "receipt.key"


def load_or_create_key(data_dir: str) -> bytes:
    """This installation's signing key; made once, readable only by its owner."""
    path = Path(data_dir) / _KEY_FILE
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o600)
        path.write_bytes(secrets.token_bytes(32))
    return path.read_bytes()


def _sign(key: bytes, body: str) -> str:
    return hmac.new(key, body.encode("utf-8"), hashlib.sha256).hexdigest()


def issue(key: bytes, *, kind: str, reference: str, places: int, at: datetime) -> str:
    body = json.dumps({"kind": kind, "reference": reference, "places": places, "at": at.isoformat()}, sort_keys=True)
    return base64.urlsafe_b64encode(json.dumps({"body": body, "signature": _sign(key, body)}).encode()).decode()


def verify(key: bytes, receipt: str) -> Optional[dict]:
    """What the receipt says, or None if it was not issued by this installation or was changed."""
    try:
        envelope = json.loads(base64.urlsafe_b64decode(receipt.encode()))
        body, signature = envelope["body"], envelope["signature"]
        return json.loads(body) if hmac.compare_digest(_sign(key, body), signature) else None
    except (ValueError, KeyError, TypeError):
        return None
