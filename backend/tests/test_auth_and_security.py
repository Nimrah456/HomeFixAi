"""Unit tests for password hashing, JWT issuance/validation, and rate limiting."""

import pytest
from fastapi import HTTPException

from app.core.security import (
    SlidingWindowRateLimiter,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_argon2_password_roundtrip():
    hashed = hash_password("SuperSecret123!")
    assert hashed != "SuperSecret123!"
    assert verify_password("SuperSecret123!", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_token_roundtrip_and_invalid():
    token = create_access_token(subject="user-42", role="admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-42"
    assert payload["role"] == "admin"

    with pytest.raises(HTTPException) as exc_info:
        decode_access_token("not-a-valid-jwt")
    assert exc_info.value.status_code == 401


def test_sliding_window_rate_limiter():
    limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=60)
    limiter.check("127.0.0.1")
    limiter.check("127.0.0.1")
    limiter.check("127.0.0.1")
    with pytest.raises(HTTPException) as exc_info:
        limiter.check("127.0.0.1")
    assert exc_info.value.status_code == 429
    limiter.reset()
    limiter.check("127.0.0.1")
