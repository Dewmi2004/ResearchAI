from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library.routes_documents import get_document

router = APIRouter(tags=["library"])


@router.get("/documents/{document_id}/text")
def read_text(document_id: int, page: int | None = Query(None, ge=1),
              db: Session = Depends(get_db)):
    doc = get_document(db, document_id)
    if doc.text is None:
        raise HTTPException(409, f"Text not available (status: {doc.status})")
    pages = doc.text.split("\f")
    if page is None:
        return {"document_id": doc.id, "page_count": len(pages), "page": None, "text": "\n\n".join(pages)}
    if page > len(pages):
        raise HTTPException(404, f"Document has {len(pages)} pages")
    return {"document_id": doc.id, "page_count": len(pages), "page": page, "text": pages[page - 1]}
