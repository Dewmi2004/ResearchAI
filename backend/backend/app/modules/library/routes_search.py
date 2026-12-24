"""Semantic search over library chunks (hybrid: embedding cosine + keyword coverage).

Vectors are scored in Python, which is fine for thousands of chunks. For larger libraries move the
`chunk_embeddings` vectors to pgvector (see migration 004 notes) and push the ranking into SQL.
"""
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.library.models import Document
from app.modules.library.models_chunk import Chunk
from app.modules.library.models_embedding import ChunkEmbedding
from app.modules.library.step_embed import model_name
from app.modules.research_engine.embeddings import cosine, get_embedder, tokenize

router = APIRouter(tags=["library"])
W_SEMANTIC, W_KEYWORD = 0.7, 0.3


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(10, ge=1, le=50)
    max_per_document: int = Field(3, ge=1, le=50)
    min_score: float = Field(0.0, ge=0.0, le=1.0)
    document_ids: list[int] | None = None
    folder_id: int | None = None          # needs part 36
    include_subfolders: bool = True
    tag: str | None = None                # needs part 37


class SearchHit(BaseModel):
    score: float
    semantic: float
    keyword: float
    chunk_id: int
    document_id: int
    document_title: str | None
    filename: str
    page_start: int
    page_end: int
    text: str


class SearchResponse(BaseModel):
    query: str
    model: str
    count: int
    results: list[SearchHit]


def _apply_filters(db: Session, stmt, body: SearchRequest):
    if body.document_ids is not None:
        stmt = stmt.where(Document.id.in_(body.document_ids))
    if body.folder_id is not None:
        try:
            from app.modules.library.models_folder import FolderDocument, folder_tree_ids
        except ImportError:
            raise HTTPException(400, "Folder filtering requires part 36")
        ids = folder_tree_ids(db, body.folder_id) if body.include_subfolders else {body.folder_id}
        stmt = stmt.where(Document.id.in_(
            select(FolderDocument.document_id).where(FolderDocument.folder_id.in_(ids))))
    if body.tag is not None:
        try:
            from app.modules.library.models_tag import DocumentTag, Tag, normalize_tag
        except ImportError:
            raise HTTPException(400, "Tag filtering requires part 37")
        try:
            tag = normalize_tag(body.tag)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        stmt = stmt.where(Document.id.in_(
            select(DocumentTag.document_id).join(Tag, Tag.id == DocumentTag.tag_id).where(Tag.name == tag)))
    return stmt


@router.post("/search", response_model=SearchResponse)
def search_library(body: SearchRequest, db: Session = Depends(get_db)):
    embedder = get_embedder()
    query_vec = embedder.embed(body.query)
    q_terms = set(tokenize(body.query))

    stmt = (select(ChunkEmbedding.vector, Chunk, Document)
            .join(Chunk, Chunk.id == ChunkEmbedding.chunk_id)
            .join(Document, Document.id == Chunk.document_id)
            .where(Document.status == "ready"))
    rows = db.execute(_apply_filters(db, stmt, body)).all()

    scored = []
    for vec, chunk, doc in rows:
        semantic = max(0.0, cosine(query_vec, vec))  # 0 if dims differ (stale model): use /reembed
        keyword = len(q_terms & set(tokenize(chunk.text))) / len(q_terms) if q_terms else 0.0
        score = W_SEMANTIC * semantic + W_KEYWORD * keyword
        if score >= body.min_score and score > 0:
            scored.append((score, semantic, keyword, chunk, doc))
    scored.sort(key=lambda t: t[0], reverse=True)

    per_doc: dict[int, int] = defaultdict(int)
    hits: list[SearchHit] = []
    for score, semantic, keyword, chunk, doc in scored:
        if per_doc[doc.id] >= body.max_per_document:
            continue
        per_doc[doc.id] += 1
        hits.append(SearchHit(
            score=round(score, 4), semantic=round(semantic, 4), keyword=round(keyword, 4),
            chunk_id=chunk.id, document_id=doc.id, document_title=doc.title, filename=doc.filename,
            page_start=chunk.page_start, page_end=chunk.page_end, text=chunk.text))
        if len(hits) == body.top_k:
            break
    return SearchResponse(query=body.query, model=model_name(embedder), count=len(hits), results=hits)
