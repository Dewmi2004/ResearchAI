from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library.models_chunk import Chunk
from app.modules.library.models_embedding import ChunkEmbedding
from app.modules.library.routes_documents import get_document
from app.modules.library.step_embed import embed_document, model_name
from app.modules.research_engine.embeddings import get_embedder

router = APIRouter(tags=["library"])


@router.get("/embeddings/stats")
def embedding_stats(db: Session = Depends(get_db)):
    total_chunks = db.scalar(select(func.count()).select_from(Chunk)) or 0
    rows = db.execute(select(ChunkEmbedding.model, ChunkEmbedding.dim, func.count())
                      .group_by(ChunkEmbedding.model, ChunkEmbedding.dim)).all()
    models = [{"model": m, "dim": d, "count": c} for m, d, c in rows]
    return {"active_model": model_name(get_embedder()), "chunks": total_chunks,
            "embedded": sum(m["count"] for m in models), "models": models}


@router.post("/documents/{document_id}/reembed")
def reembed_document(document_id: int, db: Session = Depends(get_db)):
    """Rebuild a document's embeddings with the currently active embedder (e.g. after switching to sbert)."""
    doc = get_document(db, document_id)
    n = embed_document(db, doc.id)
    db.commit()
    return {"document_id": doc.id, "embedded": n, "model": model_name(get_embedder())}
