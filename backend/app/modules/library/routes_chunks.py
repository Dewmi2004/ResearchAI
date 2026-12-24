from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library.models_chunk import Chunk
from app.modules.library.routes_documents import get_document

router = APIRouter(tags=["library"])


class ChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    idx: int
    page_start: int
    page_end: int
    word_count: int
    text: str


@router.get("/documents/{document_id}/chunks", response_model=list[ChunkOut])
def list_chunks(document_id: int, limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
                db: Session = Depends(get_db)):
    get_document(db, document_id)
    stmt = (select(Chunk).where(Chunk.document_id == document_id)
            .order_by(Chunk.idx).limit(limit).offset(offset))
    return db.scalars(stmt).all()
