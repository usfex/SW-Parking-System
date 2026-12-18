"""Password hashing."""

import hashlib
import hmac
import os
from abc import ABC, abstractmethod


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verify(self, password: str, stored_hash: str) -> bool: ...


class Pbkdf2Hasher(PasswordHasher):
    """Salted PBKDF2-SHA256. The plain password is never stored."""

    def __init__(self, iterations: int = 600_000):
        self._iterations = iterations

    def hash(self, password: str) -> str:
        salt = os.urandom(16)
        digest = self._digest(password, salt, self._iterations)
        return f"{self._iterations}${salt.hex()}${digest.hex()}"

    def verify(self, password: str, stored_hash: str) -> bool:
        iterations, salt, digest = stored_hash.split("$")
        candidate = self._digest(password, bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(candidate, bytes.fromhex(digest))

    @staticmethod
    def _digest(password: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
