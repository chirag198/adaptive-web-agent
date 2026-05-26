"""Encryption tests."""
from src.utils.encryption import decrypt, encrypt


def test_encrypt_roundtrip():
    cipher = encrypt("secret-value")
    assert cipher.startswith("encrypted:")
    assert decrypt(cipher) == "secret-value"


def test_decrypt_plaintext_passes_through():
    assert decrypt("plain") == "plain"


def test_decrypt_corrupted_returns_empty():
    assert decrypt("encrypted:not-a-real-token") == ""
