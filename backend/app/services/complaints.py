"""Anonymous complaints. The student's identity is NEVER passed into this module.

The student receives a random tracking code once. We store only its SHA-256 hash, so even a DB
dump cannot be used to look a complaint up, and nothing links a complaint to a user account.
"""
import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Complaint

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I confusion


def _hash(code: str) -> str:
    normalised = "".join(ch for ch in code.upper() if ch.isalnum())
    return hashlib.sha256(normalised.encode()).hexdigest()


def _new_code() -> str:
    raw = "".join(secrets.choice(_ALPHABET) for _ in range(12))  # ~60 bits
    return f"ANON-{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def submit(db: Session, category: str, description: str) -> str:
    code = _new_code()
    db.add(Complaint(category=category, description=description, tracking_hash=_hash(code)))
    db.commit()
    return code


def track(db: Session, code: str) -> Complaint | None:
    return db.scalar(select(Complaint).where(Complaint.tracking_hash == _hash(code)))
