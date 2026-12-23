import os

from fastapi import (APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query,
                     Response, UploadFile)
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library import dedupe, pipeline, storage
from app.modules.library.hooks import run_delete_hooks
from app.modules.library.models import Document
from app.modules.library.schemas import DocumentOut, UploadOut

router = APIRouter(prefix="/documents", tags=["library"])


def get_document(db: Session, document_id: int) -> Document:
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(404, "Document not found")
    return doc


@router.post("", response_model=UploadOut, status_code=201)
def upload_document(background: BackgroundTasks, response: Response,
                    file: UploadFile = File(...), title: str | None = Form(None),
                    db: Session = Depends(get_db)):
    limit = storage.max_bytes()
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File exceeds {limit // (1024 * 1024) or '<1'} MB limit")
    if not data:
        raise HTTPException(400, "Empty file")
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(415, "Only PDF files are supported")

    sha = storage.sha256_hex(data)
    existing = dedupe.find_duplicate(db, sha)
    if existing is not None:
        response.status_code = 200
        return {"document": existing, "duplicate": True}

    title = (title or "").strip() or None
    doc = Document(
        filename=os.path.basename(file.filename or "document.pdf")[:255] or "document.pdf",
        title=title, size_bytes=len(data), sha256=sha,
        storage_path=storage.save_bytes(data), status="uploaded",
        meta={"title_source": "user"} if title else {})
    db.add(doc)
    db.commit()
    background.add_task(pipeline.run_pipeline, doc.id)
    return {"document": doc, "duplicate": False}


@router.get("", response_model=list[DocumentOut])
def list_documents(status: str | None = None, q: str | None = None,
                   limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                   db: Session = Depends(get_db)):
    stmt = select(Document).order_by(Document.id.desc()).limit(limit).offset(offset)
    if status:
        stmt = stmt.where(Document.status == status)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Document.filename.ilike(like), Document.title.ilike(like)))
    return db.scalars(stmt).all()


@router.get("/{document_id}", response_model=DocumentOut)
def read_document(document_id: int, db: Session = Depends(get_db)):
    return get_document(db, document_id)


@router.get("/{document_id}/file")
def download_document(document_id: int, db: Session = Depends(get_db)):
    doc = get_document(db, document_id)
    if not os.path.exists(doc.storage_path):
        raise HTTPException(410, "Stored file is missing")
    return FileResponse(doc.storage_path, media_type="application/pdf", filename=doc.filename)


@router.post("/{document_id}/reprocess", response_model=DocumentOut, status_code=202)
def reprocess_document(document_id: int, background: BackgroundTasks,
                       db: Session = Depends(get_db)):
    doc = get_document(db, document_id)
    doc.status, doc.error = "uploaded", None
    db.commit()
    background.add_task(pipeline.run_pipeline, doc.id)
    return doc


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, db: Session = Depends(get_db)):
    doc = get_document(db, document_id)
    run_delete_hooks(db, doc.id)
    path = doc.storage_path
    db.delete(doc)
    db.commit()
    storage.delete_file(path)
