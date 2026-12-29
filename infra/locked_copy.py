"""An export that only its passphrase opens (Layer 12): scrypt for the key, Fernet (AES and HMAC) for the rest.

A forgotten passphrase cannot be recovered, by design; the page says so before it makes one."""
from __future__ import annotations

import base64
import json
import secrets
from hashlib import scrypt

from cryptography.fernet import Fernet, InvalidToken

FORMAT = "nova-locked/1"


class WrongPassphrase(ValueError):
    """Or a file that was changed; the two cannot be told apart."""


def _key(passphrase: str, salt: bytes) -> Fernet:
    made = scrypt(passphrase.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=2**26, dklen=32)
    return Fernet(base64.urlsafe_b64encode(made))


def lock(archive: dict, passphrase: str) -> dict:
    salt = secrets.token_bytes(16)
    body = _key(passphrase, salt).encrypt(json.dumps(archive, ensure_ascii=False).encode())
    return {"format": FORMAT, "salt": base64.b64encode(salt).decode(), "body": body.decode()}


def is_locked(file) -> bool:
    return isinstance(file, dict) and file.get("format") == FORMAT


def unlock(file: dict, passphrase: str) -> dict:
    try:
        return json.loads(_key(passphrase, base64.b64decode(file["salt"])).decrypt(file["body"].encode()))
    except InvalidToken:
        raise WrongPassphrase from None
