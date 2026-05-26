"""Auth utility tests."""
from __future__ import annotations

import pytest

from src.exceptions import AuthenticationError
from src.utils.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("hunter2!")
    assert verify_password("hunter2!", h)
    assert not verify_password("wrong", h)


def test_access_token_roundtrip():
    token, _exp = create_access_token("user-abc")
    payload = decode_token(token)
    assert payload["sub"] == "user-abc"
    assert payload["type"] == "access"


def test_refresh_token_type_enforced():
    refresh = create_refresh_token("u1")
    with pytest.raises(AuthenticationError):
        decode_token(refresh, expected_type="access")
    assert decode_token(refresh, expected_type="refresh")["sub"] == "u1"


def test_invalid_token_raises():
    with pytest.raises(AuthenticationError):
        decode_token("not-a-token")
