from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, delete, select
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.modules.library.hooks import register_delete_hook
from app.modules.library.models_chunk import Chunk


class ChunkEmbedding(Base):
    """One embedding per chunk. `model` records which embedder produced it so a backend
    switch (hashing -> sbert) can be detected and re-embedded."""
    __tablename__ = "chunk_embeddings"

    chunk_id: Mapped[int] = mapped_column(ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True)
    model: Mapped[str] = mapped_column(String(100), index=True)
    dim: Mapped[int] = mapped_column(Integer)
    vector: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),
                                                 default=lambda: datetime.now(timezone.utc))


def _delete_embeddings(db, document_id: int) -> None:
    ids = select(Chunk.id).where(Chunk.document_id == document_id)
    db.execute(delete(ChunkEmbedding).where(ChunkEmbedding.chunk_id.in_(ids)))


register_delete_hook(10, _delete_embeddings, derived=True)  # before chunks (priority 20)
