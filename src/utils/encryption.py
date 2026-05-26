"""Symmetric encryption for sensitive profile fields (Fernet/AES)."""
from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from src.config import settings


def _key() -> bytes:
    """Derive a 32-byte URL-safe key from SECRET_KEY (deterministic)."""
    h = hashlib.sha256(settings.secret_key.encode()).digest()
    return base64.urlsafe_b64encode(h)


_fernet = Fernet(_key())


def encrypt(plaintext: str) -> str:
    return "encrypted:" + _fernet.encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    if not ciphertext.startswith("encrypted:"):
        return ciphertext
    try:
        return _fernet.decrypt(ciphertext.removeprefix("encrypted:").encode()).decode()
    except InvalidToken:
        return ""
