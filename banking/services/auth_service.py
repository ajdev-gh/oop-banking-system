"""Salted PBKDF2-HMAC-SHA256 password hashing and verification."""

import base64
import hashlib
import hmac
import os


class PasswordHasher:
    """Securely hashes and verifies passwords using PBKDF2-HMAC-SHA256 with a random salt."""

    ITERATIONS = 200_000
    SALT_BYTES = 16

    @classmethod
    def hash_password(cls, plain_password: str) -> str:
        if not plain_password or len(plain_password) < 4:
            raise ValueError("Password must be at least 4 characters long.")
        salt = os.urandom(cls.SALT_BYTES)
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt,
            cls.ITERATIONS,
        )
        salt_b64 = base64.b64encode(salt).decode("ascii")
        hash_b64 = base64.b64encode(derived).decode("ascii")
        return f"pbkdf2_sha256${cls.ITERATIONS}${salt_b64}${hash_b64}"

    @classmethod
    def verify_password(cls, plain_password: str, stored_hash: str) -> bool:
        try:
            algorithm, iter_str, salt_b64, hash_b64 = stored_hash.split("$", 3)
            if algorithm != "pbkdf2_sha256":
                return False
            iterations = int(iter_str)
            salt = base64.b64decode(salt_b64.encode("ascii"))
            expected = base64.b64decode(hash_b64.encode("ascii"))
        except (ValueError, TypeError):
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual, expected)
