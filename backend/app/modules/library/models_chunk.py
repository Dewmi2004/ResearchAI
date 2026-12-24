from sqlalchemy import ForeignKey, Integer, Text, UniqueConstraint, delete
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.library.hooks import register_delete_hook


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (UniqueConstraint("document_id", "idx", name="uq_chunk_doc_idx"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    page_start: Mapped[int] = mapped_column(Integer)
    page_end: Mapped[int] = mapped_column(Integer)
    word_count: Mapped[int] = mapped_column(Integer)


def _delete_chunks(db, document_id: int) -> None:
    db.execute(delete(Chunk).where(Chunk.document_id == document_id))


register_delete_hook(20, _delete_chunks, derived=True)
