import re

from sqlalchemy import ForeignKey, String, delete
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.library.hooks import register_delete_hook

_TAG_RE = re.compile(r"^[a-z0-9][a-z0-9 _.\-/+]{0,49}$")


def normalize_tag(raw: str) -> str:
    """Lower-case, collapse whitespace; 1-50 chars of letters, digits, space and _ . - / +."""
    tag = " ".join(raw.strip().lower().split())
    if not _TAG_RE.match(tag):
        raise ValueError(f"Invalid tag: {raw!r}")
    return tag


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)


class DocumentTag(Base):
    __tablename__ = "document_tags"

    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True)
    tag_id: Mapped[int] = mapped_column(ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True, index=True)


def _delete_links(db, document_id: int) -> None:
    db.execute(delete(DocumentTag).where(DocumentTag.document_id == document_id))


register_delete_hook(30, _delete_links)
