"""Ingestion pipeline. Later parts add steps by dropping a `step_*.py` module with:
    NAME: str, ORDER: int, REQUIRED: bool (default True), run(db, doc) -> None
Steps run in ORDER. A failing REQUIRED step marks the document failed; a failing
non-required step is recorded under doc.meta["warnings"] and processing continues.
"""
import importlib
import logging
import pkgutil

from app.core.database import SessionLocal
from app.modules.library.hooks import run_delete_hooks
from app.modules.library.models import Document

log = logging.getLogger(__name__)


def load_steps() -> list:
    import app.modules.library as pkg

    mods = [importlib.import_module(f"{pkg.__name__}.{m.name}")
            for m in pkgutil.iter_modules(pkg.__path__) if m.name.startswith("step_")]
    return sorted(mods, key=lambda s: s.ORDER)


def run_pipeline(document_id: int) -> None:
    db = SessionLocal()
    try:
        doc = db.get(Document, document_id)
        if doc is None:
            return
        run_delete_hooks(db, document_id, derived_only=True)  # clear regenerable data
        doc.status, doc.error = "processing", None
        doc.meta = {k: v for k, v in (doc.meta or {}).items() if k != "warnings"}
        db.commit()

        for step in load_steps():
            try:
                step.run(db, doc)
                db.commit()
            except Exception as exc:
                db.rollback()
                doc = db.get(Document, document_id)
                if getattr(step, "REQUIRED", True):
                    doc.status, doc.error = "failed", f"{step.NAME}: {exc}"
                    db.commit()
                    return
                log.warning("step %s failed for document %s: %s", step.NAME, document_id, exc)
                meta = dict(doc.meta or {})
                meta["warnings"] = [*meta.get("warnings", []), f"{step.NAME}: {exc}"]
                doc.meta = meta
                db.commit()

        doc.status = "ready"
        db.commit()
    except Exception as exc:  # last resort: never leave a document stuck in "processing"
        db.rollback()
        doc = db.get(Document, document_id)
        if doc is not None:
            doc.status, doc.error = "failed", f"pipeline: {exc}"
            db.commit()
    finally:
        db.close()
