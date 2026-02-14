import base64
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


settings = get_settings()


def _get_key() -> bytes:
    if settings.field_encryption_key_base64:
        return base64.b64decode(settings.field_encryption_key_base64)
    # Dev fallback only. In production this key must come from secret manager.
    return bytes.fromhex("00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff")


def encrypt_text(plaintext: str) -> str:
    key = _get_key()
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("utf-8")


def decrypt_text(blob_base64: str) -> str:
    key = _get_key()
    data = base64.b64decode(blob_base64)
    nonce = data[:12]
    ciphertext = data[12:]
    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")
