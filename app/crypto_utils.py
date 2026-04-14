from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _derive_key(master_password: str, salt: bytes) -> bytes:
    if not master_password:
        raise ValueError("BACKUP_MASTER_PASSWORD is not set")
    kdf = PBKDF2HMAC(algorithm=SHA256(), length=32, salt=salt, iterations=250_000)
    return kdf.derive(master_password.encode("utf-8"))


def get_or_create_kdf_salt(db) -> bytes:
    row = db.execute("SELECT v FROM app_kv WHERE k = ?", ("kdf_salt",)).fetchone()
    if row:
        return bytes(row["v"])
    salt = os.urandom(16)
    db.execute("INSERT INTO app_kv(k, v) VALUES(?, ?)", ("kdf_salt", salt))
    db.commit()
    return salt


def encrypt_bytes(plaintext: bytes, *, key: bytes, aad: Optional[bytes] = None) -> tuple[bytes, bytes]:
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, aad)
    return nonce, ciphertext


def decrypt_bytes(ciphertext: bytes, *, key: bytes, nonce: bytes, aad: Optional[bytes] = None) -> bytes:
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, aad)


