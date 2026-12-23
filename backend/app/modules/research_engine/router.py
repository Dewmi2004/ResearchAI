from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.modules.research_engine import service
from app.modules.research_engine.export import to_bibtex
from app.modules.research_engine.models import Paper, ResearchQuery
from app.modules.research_engine.providers import PROVIDERS
from app.modules.research_engine.schemas import (BookmarkUpdate, PaperOut, QueryDetail,
                                                 QueryOut, ResultOut, SearchRequest)

router = APIRouter()


def _get_query(db: Session, query_id: int) -> ResearchQuery:
    rq = db.scalar(select(ResearchQuery).options(
        selectinload(ResearchQuery.results)).where(ResearchQuery.id == query_id))
    if rq is None:
        raise HTTPException(404, "Query not found")
    return rq


@router.get("/sources")
def list_sources():
    return {"sources": sorted(PROVIDERS)}


@router.post("/queries", response_model=QueryOut, status_code=202)
def create_query(body: SearchRequest, background: BackgroundTasks, db: Session = Depends(get_db)):
    unknown = [s for s in body.sources if s not in PROVIDERS]
    if unknown:
        raise HTTPException(422, f"Unknown sources: {unknown}")
    rq = service.create_query(db, body.query, body.sources, body.max_results)
    background.add_task(service.run_query, rq.id)
    return rq


@router.get("/queries", response_model=list[QueryOut])
def list_queries(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                 db: Session = Depends(get_db)):
    stmt = select(ResearchQuery).order_by(ResearchQuery.id.desc()).limit(limit).offset(offset)
    return db.scalars(stmt).all()


@router.get("/queries/{query_id}", response_model=QueryDetail)
def get_query(query_id: int, db: Session = Depends(get_db)):
    return _get_query(db, query_id)


@router.get("/queries/{query_id}/results", response_model=list[ResultOut])
def get_results(query_id: int, db: Session = Depends(get_db)):
    return _get_query(db, query_id).results


@router.get("/queries/{query_id}/summary")
def get_summary(query_id: int, db: Session = Depends(get_db)):
    rq = _get_query(db, query_id)
    if rq.summary is None:
        raise HTTPException(409, f"Summary not available (status: {rq.status})")
    return rq.summary


@router.get("/queries/{query_id}/export")
def export_query(query_id: int, format: str = Query("bibtex", pattern="^(bibtex|json)$"),
                 db: Session = Depends(get_db)):
    rq = _get_query(db, query_id)
    papers = [r.paper for r in rq.results]
    if format == "json":
        return [PaperOut.model_validate(p).model_dump() for p in papers]
    return Response(to_bibtex(papers), media_type="application/x-bibtex")


@router.delete("/queries/{query_id}", status_code=204)
def delete_query(query_id: int, db: Session = Depends(get_db)):
    db.delete(_get_query(db, query_id))
    db.commit()


@router.get("/papers/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: int, db: Session = Depends(get_db)):
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise HTTPException(404, "Paper not found")
    return paper


@router.patch("/papers/{paper_id}", response_model=PaperOut)
def bookmark_paper(paper_id: int, body: BookmarkUpdate, db: Session = Depends(get_db)):
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise HTTPException(404, "Paper not found")
    paper.bookmarked = body.bookmarked
    db.commit()
    return paper
