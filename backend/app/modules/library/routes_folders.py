from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library.models import Document
from app.modules.library.models_folder import Folder, FolderDocument, folder_tree_ids
from app.modules.library.schemas import DocumentOut

router = APIRouter(prefix="/folders", tags=["library"])


class FolderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    parent_id: int | None = None


class FolderUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    parent_id: int | None = None  # send null explicitly to move to the top level


class FolderOut(BaseModel):
    id: int
    name: str
    parent_id: int | None
    created_at: datetime
    document_count: int = 0


class DocumentIds(BaseModel):
    document_ids: list[int] = Field(min_length=1, max_length=500)


def _folder(db: Session, folder_id: int) -> Folder:
    f = db.get(Folder, folder_id)
    if f is None:
        raise HTTPException(404, "Folder not found")
    return f


def _check_name_free(db: Session, name: str, parent_id: int | None, exclude_id: int | None = None):
    stmt = select(Folder.id).where(func.lower(Folder.name) == name.lower(),
                                   Folder.parent_id.is_(None) if parent_id is None else Folder.parent_id == parent_id)
    if exclude_id is not None:
        stmt = stmt.where(Folder.id != exclude_id)
    if db.scalar(stmt) is not None:
        raise HTTPException(409, f"A folder named '{name}' already exists here")


def _out(db: Session, f: Folder) -> FolderOut:
    n = db.scalar(select(func.count()).select_from(FolderDocument).where(FolderDocument.folder_id == f.id)) or 0
    return FolderOut(id=f.id, name=f.name, parent_id=f.parent_id, created_at=f.created_at, document_count=n)


@router.post("", response_model=FolderOut, status_code=201)
def create_folder(body: FolderCreate, db: Session = Depends(get_db)):
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "Folder name cannot be blank")
    if body.parent_id is not None:
        _folder(db, body.parent_id)
    _check_name_free(db, name, body.parent_id)
    f = Folder(name=name, parent_id=body.parent_id)
    db.add(f)
    db.commit()
    return _out(db, f)


@router.get("", response_model=list[FolderOut])
def list_folders(db: Session = Depends(get_db)):
    """Flat list; clients build the tree from parent_id."""
    counts = dict(db.execute(select(FolderDocument.folder_id, func.count())
                             .group_by(FolderDocument.folder_id)).all())
    folders = db.scalars(select(Folder).order_by(Folder.name)).all()
    return [FolderOut(id=f.id, name=f.name, parent_id=f.parent_id, created_at=f.created_at,
                      document_count=counts.get(f.id, 0)) for f in folders]


@router.get("/{folder_id}", response_model=FolderOut)
def read_folder(folder_id: int, db: Session = Depends(get_db)):
    return _out(db, _folder(db, folder_id))


@router.patch("/{folder_id}", response_model=FolderOut)
def update_folder(folder_id: int, body: FolderUpdate, db: Session = Depends(get_db)):
    f = _folder(db, folder_id)
    new_name = body.name.strip() if body.name is not None else f.name
    new_parent = body.parent_id if "parent_id" in body.model_fields_set else f.parent_id
    if not new_name:
        raise HTTPException(422, "Folder name cannot be blank")
    if new_parent is not None:
        _folder(db, new_parent)
        if new_parent in folder_tree_ids(db, f.id):
            raise HTTPException(400, "Cannot move a folder into itself or its own subfolder")
    _check_name_free(db, new_name, new_parent, exclude_id=f.id)
    f.name, f.parent_id = new_name, new_parent
    db.commit()
    return _out(db, f)


@router.delete("/{folder_id}", status_code=204)
def delete_folder(folder_id: int, db: Session = Depends(get_db)):
    """Deletes the folder and its subfolders. Documents themselves are kept."""
    _folder(db, folder_id)
    ids = folder_tree_ids(db, folder_id)
    db.execute(delete(FolderDocument).where(FolderDocument.folder_id.in_(ids)))
    db.execute(delete(Folder).where(Folder.id.in_(ids)))
    db.commit()


@router.post("/{folder_id}/documents")
def add_documents(folder_id: int, body: DocumentIds, db: Session = Depends(get_db)):
    _folder(db, folder_id)
    wanted = set(body.document_ids)
    existing = set(db.scalars(select(Document.id).where(Document.id.in_(wanted))).all())
    if existing != wanted:
        raise HTTPException(404, f"Documents not found: {sorted(wanted - existing)}")
    present = set(db.scalars(select(FolderDocument.document_id).where(
        FolderDocument.folder_id == folder_id, FolderDocument.document_id.in_(wanted))).all())
    for doc_id in wanted - present:
        db.add(FolderDocument(folder_id=folder_id, document_id=doc_id))
    db.commit()
    return {"added": len(wanted - present), "already_present": len(present)}


@router.delete("/{folder_id}/documents/{document_id}", status_code=204)
def remove_document(folder_id: int, document_id: int, db: Session = Depends(get_db)):
    _folder(db, folder_id)
    link = db.get(FolderDocument, (folder_id, document_id))
    if link is None:
        raise HTTPException(404, "Document is not in this folder")
    db.delete(link)
    db.commit()


@router.get("/{folder_id}/documents", response_model=list[DocumentOut])
def folder_documents(folder_id: int, include_subfolders: bool = False,
                     limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                     db: Session = Depends(get_db)):
    _folder(db, folder_id)
    ids = folder_tree_ids(db, folder_id) if include_subfolders else {folder_id}
    stmt = (select(Document).where(Document.id.in_(
        select(FolderDocument.document_id).where(FolderDocument.folder_id.in_(ids))))
        .order_by(Document.id.desc()).limit(limit).offset(offset))
    return db.scalars(stmt).all()
