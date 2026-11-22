"""Тесты хеширования паролей (src/security/security.py)."""

from src.security.security import hash_password, verify_password


def test_hash_password_returns_bcrypt_hash() -> None:
    hashed = hash_password("my-secret-password")
    assert hashed != "my-secret-password"
    assert hashed.startswith("$2")  # bcrypt-подпись


def test_verify_password_accepts_correct_password() -> None:
    hashed = hash_password("my-secret-password")
    assert verify_password("my-secret-password", hashed)


def test_verify_password_rejects_wrong_password() -> None:
    hashed = hash_password("my-secret-password")
    assert not verify_password("another-password", hashed)


def test_hash_password_truncates_over_72_bytes() -> None:
    # bcrypt работает максимум с 72 байтами — длинный пароль не должен падать
    long_password = "a" * 200
    hashed = hash_password(long_password)
    assert verify_password(long_password, hashed)
