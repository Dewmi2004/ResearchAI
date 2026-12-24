from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library.models import Document
from app.modules.library.models_tag import DocumentTag, Tag, normalize_tag
from app.modules.library.routes_documents import get_document
from app.modules.library.schemas import DocumentOut

router = APIRouter(tags=["library"])


class TagsIn(BaseModel):
    tags: list[str] = Field(min_length=1, max_length=20)


def _norm(raw: str) -> str:
    try:
        return normalize_tag(raw)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


def _doc_tags(db: Session, document_id: int) -> list[str]:
    return list(db.scalars(select(Tag.name).join(DocumentTag, DocumentTag.tag_id == Tag.id)
                           .where(DocumentTag.document_id == document_id).order_by(Tag.name)).all())


@router.get("/tags")
def list_tags(db: Session = Depends(get_db)):
    rows = db.execute(select(Tag.name, func.count(DocumentTag.document_id).label("n"))
                      .join(DocumentTag, DocumentTag.tag_id == Tag.id)
                      .group_by(Tag.name).order_by(func.count(DocumentTag.document_id).desc(), Tag.name)).all()
    return [{"name": name, "count": n} for name, n in rows]


@router.get("/documents/{document_id}/tags")
def get_tags(document_id: int, db: Session = Depends(get_db)):
    get_document(db, document_id)
    return {"document_id": document_id, "tags": _doc_tags(db, document_id)}


@router.post("/documents/{document_id}/tags")
def add_tags(document_id: int, body: TagsIn, db: Session = Depends(get_db)):
    """Idempotent: attaching an existing tag is a no-op. Returns the document's full tag list."""
    get_document(db, document_id)
    names = {_norm(t) for t in body.tags}
    for name in sorted(names):
        tag = db.scalar(select(Tag).where(Tag.name == name))
        if tag is None:
            tag = Tag(name=name)
            db.add(tag)
            db.flush()
        if db.get(DocumentTag, (document_id, tag.id)) is None:
            db.add(DocumentTag(document_id=document_id, tag_id=tag.id))
    db.commit()
    return {"document_id": document_id, "tags": _doc_tags(db, document_id)}


@router.delete("/documents/{document_id}/tags/{name}", status_code=204)
def remove_tag(document_id: int, name: str, db: Session = Depends(get_db)):
    get_document(db, document_id)
    tag = db.scalar(select(Tag).where(Tag.name == _norm(name)))
    link = db.get(DocumentTag, (document_id, tag.id)) if tag else None
    if link is None:
        raise HTTPException(404, "Tag is not attached to this document")
    db.delete(link)
    db.commit()


@router.get("/tags/{name}/documents", response_model=list[DocumentOut])
def documents_with_tag(name: str, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                       db: Session = Depends(get_db)):
    stmt = (select(Document).where(Document.id.in_(
        select(DocumentTag.document_id).join(Tag, Tag.id == DocumentTag.tag_id).where(Tag.name == _norm(name))))
        .order_by(Document.id.desc()).limit(limit).offset(offset))
    return db.scalars(stmt).all()
