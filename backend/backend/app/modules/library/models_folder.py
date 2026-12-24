from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, delete, select
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.library.hooks import register_delete_hook


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Folder(Base):
    __tablename__ = "folders"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("folders.id", ondelete="CASCADE"),
                                                  nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class FolderDocument(Base):
    """A document can live in several folders (collections)."""
    __tablename__ = "folder_documents"

    folder_id: Mapped[int] = mapped_column(ForeignKey("folders.id", ondelete="CASCADE"), primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"),
                                             primary_key=True, index=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


def folder_tree_ids(db, folder_id: int) -> set[int]:
    """The folder plus all of its descendants."""
    found, frontier = {folder_id}, {folder_id}
    while frontier:
        children = set(db.scalars(select(Folder.id).where(Folder.parent_id.in_(frontier))).all())
        frontier = children - found
        found |= children
    return found


def _delete_links(db, document_id: int) -> None:
    db.execute(delete(FolderDocument).where(FolderDocument.document_id == document_id))


register_delete_hook(30, _delete_links)
