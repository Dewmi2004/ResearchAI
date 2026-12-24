"""Ingestion step: split extracted text into overlapping chunks."""
import os

from app.modules.library.chunking import chunk_text
from app.modules.library.models_chunk import Chunk

NAME = "chunk"
ORDER = 20
REQUIRED = True


def run(db, doc) -> None:
    target = int(os.getenv("LIBRARY_CHUNK_WORDS", "200"))
    overlap = int(os.getenv("LIBRARY_CHUNK_OVERLAP", "40"))
    chunks = chunk_text((doc.text or "").split("\f"), target, overlap)
    if not chunks:
        raise ValueError("no chunks produced")
    for c in chunks:  # derived data was already cleared by the pipeline before steps ran
        db.add(Chunk(document_id=doc.id, **c))
    meta = dict(doc.meta or {})
    meta["chunk_count"] = len(chunks)
    doc.meta = meta
