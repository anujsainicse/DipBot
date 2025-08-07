"""Encryption utilities for sensitive data."""
import base64
import os
from typing import Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2

from app.core.config import settings


class CryptoManager:
    """Manager for encrypting and decrypting sensitive data."""

    def __init__(self, key: Optional[str] = None):
        """Initialize crypto manager with encryption key."""
        if key:
            self.cipher = Fernet(key.encode())
        else:
            self.cipher = self._get_cipher()

    def _get_cipher(self) -> Fernet:
        """Get or create encryption cipher."""
        encryption_key = settings.ENCRYPTION_KEY
        if not encryption_key:
            encryption_key = self._generate_key()
        return Fernet(encryption_key.encode())

    def _generate_key(self) -> str:
        """Generate a new encryption key."""
        return Fernet.generate_key().decode()

    @staticmethod
    def derive_key(password: str, salt: bytes) -> bytes:
        """Derive encryption key from password and salt."""
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext string."""
        if not plaintext:
            return ""
        encrypted = self.cipher.encrypt(plaintext.encode())
        return base64.urlsafe_b64encode(encrypted).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext string."""
        if not ciphertext:
            return ""
        try:
            decoded = base64.urlsafe_b64decode(ciphertext.encode())
            decrypted = self.cipher.decrypt(decoded)
            return decrypted.decode()
        except Exception:
            return ""

    @staticmethod
    def generate_salt() -> bytes:
        """Generate random salt for key derivation."""
        return os.urandom(16)


# Global crypto manager instance
crypto_manager = CryptoManager()
