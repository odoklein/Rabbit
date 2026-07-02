from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    h = hash_password("s3cret")
    assert h != "s3cret"
    assert verify_password("s3cret", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip():
    token = create_access_token(subject="admin@rabbit.local", role="admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "admin@rabbit.local"
    assert payload["role"] == "admin"


def test_jwt_rejects_garbage():
    assert decode_access_token("not.a.jwt") is None
