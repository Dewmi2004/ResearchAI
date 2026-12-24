"""Ingestion step: embed every chunk. Reuses Module 1's embedder (read-only dependency), so the
same EMBEDDING_BACKEND setting (hashing | sbert) applies to papers and library documents."""
from sqlalchemy import delete, select

from app.modules.library.models_chunk import Chunk
from app.modules.library.models_embedding import ChunkEmbedding
from app.modules.research_engine.embeddings import get_embedder

NAME = "embed"
ORDER = 30
REQUIRED = True


def model_name(embedder) -> str:
    return getattr(embedder, "name", type(embedder).__name__)


def embed_document(db, document_id: int) -> int:
    """(Re)builds embeddings for all chunks of a document. Returns how many were written."""
    embedder = get_embedder()
    chunks = db.scalars(select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.idx)).all()
    if not chunks:
        return 0
    db.execute(delete(ChunkEmbedding).where(ChunkEmbedding.chunk_id.in_([c.id for c in chunks])))
    name = model_name(embedder)
    for c in chunks:
        vec = embedder.embed(c.text)
        db.add(ChunkEmbedding(chunk_id=c.id, model=name, dim=len(vec), vector=vec))
    return len(chunks)


def run(db, doc) -> None:
    n = embed_document(db, doc.id)
    meta = dict(doc.meta or {})
    meta["embedded_chunks"] = n
    doc.meta = meta
