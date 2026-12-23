"""Duplicate detection hook used by the upload endpoint.

Part 31 ships a no-op; part 38 replaces this file with real SHA-256 detection.
"""
from sqlalchemy.orm import Session

from app.modules.library.models import Document


def find_duplicate(db: Session, sha256: str) -> Document | None:
    return None
