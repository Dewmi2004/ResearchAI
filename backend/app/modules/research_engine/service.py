import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.research_engine import ranking, summarizer
from app.modules.research_engine.embeddings import get_embedder
from app.modules.research_engine.models import Paper, QueryResult, ResearchQuery
from app.modules.research_engine.providers import PROVIDERS

log = logging.getLogger(__name__)


def create_query(db: Session, query: str, sources: list[str], max_results: int) -> ResearchQuery:
    rq = ResearchQuery(query=query.strip(), sources=sources, max_results=max_results)
    db.add(rq)
    db.commit()
    return rq


def _upsert_paper(db: Session, raw, embedder) -> Paper:
    existing = db.scalar(select(Paper).where(Paper.source == raw.source,
                                             Paper.external_id == raw.external_id))
    if existing:
        existing.citation_count = max(existing.citation_count, raw.citation_count)
        return existing
    paper = Paper(source=raw.source, external_id=raw.external_id, title=raw.title,
                  abstract=raw.abstract, authors=raw.authors, year=raw.year, url=raw.url,
                  pdf_url=raw.pdf_url, doi=raw.doi, citation_count=raw.citation_count,
                  embedding=embedder.embed(f"{raw.title}. {raw.abstract}"))
    db.add(paper)
    db.flush()
    return paper


def run_query(query_id: int) -> None:
    """Executes a stored query end to end. Opens its own session (used as a background task)."""
    db = SessionLocal()
    try:
        rq = db.get(ResearchQuery, query_id)
        if rq is None:
            return
        rq.status = "running"
        db.commit()

        raws, errors = [], []
        for name in rq.sources:
            provider = PROVIDERS.get(name)
            if provider is None:
                errors.append(f"unknown source: {name}")
                continue
            try:  # one failing provider must not fail the whole search
                raws.extend(provider.search(rq.query, rq.max_results))
            except Exception as exc:
                log.warning("provider %s failed: %s", name, exc)
                errors.append(f"{name}: {exc}")

        unique = {}
        for r in raws:
            if not r.title:
                continue
            key = ranking.dedupe_key(r)
            prev = unique.get(key)
            # keep the richer record (longer abstract, then more citations)
            if prev is None or (len(r.abstract), r.citation_count) > (len(prev.abstract), prev.citation_count):
                unique[key] = r

        if not unique:
            rq.status = "failed"
            rq.error = "; ".join(errors) or "no results"
            rq.completed_at = datetime.now(timezone.utc)
            db.commit()
            return

        embedder = get_embedder()
        papers = [_upsert_paper(db, r, embedder) for r in unique.values()]
        items = [{"id": p.id, "title": p.title, "abstract": p.abstract, "embedding": p.embedding,
                  "citation_count": p.citation_count, "year": p.year} for p in papers]
        ranked = ranking.rank(rq.query, embedder.embed(rq.query), items)[: rq.max_results]

        db.query(QueryResult).filter(QueryResult.query_id == rq.id).delete()
        for pos, (item, score) in enumerate(ranked, start=1):
            db.add(QueryResult(query_id=rq.id, paper_id=item["id"], score=score, rank=pos))

        rq.summary = summarizer.summarize(rq.query, [i for i, _ in ranked])
        rq.status = "completed"
        rq.error = "; ".join(errors) or None  # partial provider failures are reported
        rq.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        rq = db.get(ResearchQuery, query_id)
        if rq:
            rq.status, rq.error = "failed", str(exc)
            rq.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()
