"""App-level AES-256-GCM for birth data and readings, on top of DynamoDB's own encryption.

The owner's Cognito sub is bound as associated data, so a ciphertext copied to another
user's item will not decrypt.
"""
from __future__ import annotations

import base64
import json
import os
import zlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = b"\x01"


def seal(key: bytes, owner: str, obj) -> str:
    raw = zlib.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode(), 6)
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, raw, owner.encode())
    return base64.b64encode(VERSION + nonce + ct).decode()


def open_(key: bytes, owner: str, token: str):
    blob = base64.b64decode(token)
    if blob[:1] != VERSION:
        raise ValueError("unknown ciphertext version")
    raw = AESGCM(key).decrypt(blob[1:13], blob[13:], owner.encode())
    return json.loads(zlib.decompress(raw))
