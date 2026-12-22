"""Keeps the saved database unreadable in this public repo.

The GitHub workflow commits the database after each change, so the next job can
carry on where the last one stopped. When the DB_ENCRYPTION_KEY secret is set,
the bot commits only an encrypted copy (college_reminder.db.enc) and decrypts
it when a job starts.
"""
import base64
import hashlib
import os
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

from config import config

# A fixed salt is fine here because the key itself should be long and random.
_SALT = b"college_reminder.db"

# Fingerprint of the database the last time it was encrypted, so an unchanged
# database isn't committed again on every check.
_last_saved: Optional[str] = None


def encrypted_path() -> str:
    return config.DB_PATH + ".enc"


def enabled() -> bool:
    return bool(os.getenv("DB_ENCRYPTION_KEY", "").strip())


def _cipher() -> Fernet:
    secret = os.getenv("DB_ENCRYPTION_KEY", "").strip().encode()
    key = hashlib.scrypt(secret, salt=_SALT, n=2**14, r=8, p=1, dklen=32)
    return Fernet(base64.urlsafe_b64encode(key))


def restore() -> None:
    """Decrypts the saved database, if there is one.

    Stops the job when it can't, because starting with an empty database would
    email old notices again and replace the saved state.
    """
    global _last_saved
    saved = Path(encrypted_path())
    if not saved.exists():
        return
    if not enabled():
        raise SystemExit(f"{saved} exists but DB_ENCRYPTION_KEY is not set, so the database can't be read.")
    try:
        data = _cipher().decrypt(saved.read_bytes())
    except InvalidToken:
        raise SystemExit(f"DB_ENCRYPTION_KEY does not unlock {saved}. Check the repo secret.") from None
    Path(config.DB_PATH).write_bytes(data)
    _last_saved = hashlib.sha256(data).hexdigest()


def save_if_changed() -> bool:
    """Encrypts the database if it changed since the last save. Returns True if it wrote a new copy."""
    global _last_saved
    db_file = Path(config.DB_PATH)
    if not db_file.exists():
        return False
    data = db_file.read_bytes()
    fingerprint = hashlib.sha256(data).hexdigest()
    if fingerprint == _last_saved:
        return False
    temp = Path(encrypted_path() + ".tmp")
    temp.write_bytes(_cipher().encrypt(data))
    os.replace(temp, encrypted_path())
    _last_saved = fingerprint
    return True
