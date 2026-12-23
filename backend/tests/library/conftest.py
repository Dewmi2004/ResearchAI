import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, SessionLocal
from app.main import app
from tests.library.pdfgen import make_pdf

API = "/api/v1/library"
MODULE1_TABLES = {"research_queries", "papers", "query_results"}


def upload(client, pages=("Hello world. This is a test document.",), name="doc.pdf", **form):
    """Upload a generated PDF; returns the response (background pipeline has already run)."""
    data = make_pdf(list(pages), title=form.pop("pdf_title", None))
    return client.post(f"{API}/documents", files={"file": (name, data, "application/pdf")}, data=form)


@pytest.fixture()
def lib(tmp_path, monkeypatch):
    monkeypatch.setenv("LIBRARY_DIR", str(tmp_path / "library"))
    monkeypatch.setenv("LIBRARY_ENRICH", "0")  # never hit Crossref from tests unless a test opts in
    with TestClient(app) as client:
        yield client
    db = SessionLocal()  # reset every library table between tests (Module 1 tables untouched)
    try:
        for table in reversed(Base.metadata.sorted_tables):
            if table.name not in MODULE1_TABLES:
                db.execute(table.delete())
        db.commit()
    finally:
        db.close()
