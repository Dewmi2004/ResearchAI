from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.modules.library.models_tag import DocumentTag, normalize_tag
from tests.library.conftest import API, upload

import pytest


def doc(lib, text, name="d.pdf"):
    return upload(lib, pages=[text], name=name).json()["document"]["id"]


def tag(lib, doc_id, *tags):
    return lib.post(f"{API}/documents/{doc_id}/tags", json={"tags": list(tags)})


def test_normalize_tag():
    assert normalize_tag("  Deep   Learning ") == "deep learning"
    assert normalize_tag("c++") == "c++"
    for bad in ("", "   ", "-start", "x" * 51, "bad<tag>", "emoji😀"):
        with pytest.raises(ValueError):
            normalize_tag(bad)


def test_add_get_remove_idempotent(lib):
    d = doc(lib, "A document about graphs.")
    r = tag(lib, d, "GNN", "Chemistry", "gnn").json()                          # case-insensitive dedupe
    assert r["tags"] == ["chemistry", "gnn"]
    assert tag(lib, d, "gnn").json()["tags"] == ["chemistry", "gnn"]           # idempotent
    assert lib.get(f"{API}/documents/{d}/tags").json()["tags"] == ["chemistry", "gnn"]
    assert lib.delete(f"{API}/documents/{d}/tags/GNN").status_code == 204
    assert lib.get(f"{API}/documents/{d}/tags").json()["tags"] == ["chemistry"]
    assert lib.delete(f"{API}/documents/{d}/tags/gnn").status_code == 404
    assert lib.delete(f"{API}/documents/{d}/tags/never-used").status_code == 404


def test_validation_and_missing_document(lib):
    d = doc(lib, "Some text for validation.")
    assert tag(lib, d, "ok", "-bad").status_code == 422
    assert lib.get(f"{API}/documents/{d}/tags").json()["tags"] == []           # all-or-nothing
    assert lib.post(f"{API}/documents/{d}/tags", json={"tags": []}).status_code == 422
    assert tag(lib, 999, "x").status_code == 404
    assert lib.get(f"{API}/documents/999/tags").status_code == 404


def test_tag_counts_and_documents_by_tag(lib):
    d1, d2, d3 = (doc(lib, f"Document number {i} text.", f"{i}.pdf") for i in range(3))
    tag(lib, d1, "ml", "nlp")
    tag(lib, d2, "ml")
    tag(lib, d3, "cooking")
    assert lib.get(f"{API}/tags").json() == [
        {"name": "ml", "count": 2}, {"name": "cooking", "count": 1}, {"name": "nlp", "count": 1}]
    assert {d["id"] for d in lib.get(f"{API}/tags/ML/documents").json()} == {d1, d2}
    assert lib.get(f"{API}/tags/unknown/documents").json() == []
    assert lib.get(f"{API}/tags/-bad/documents").status_code == 422


def test_delete_document_clears_tag_links(lib):
    d = doc(lib, "Short lived document.")
    tag(lib, d, "temp")
    lib.delete(f"{API}/documents/{d}")
    db = SessionLocal()
    try:
        assert db.scalar(select(func.count()).select_from(DocumentTag)) == 0
    finally:
        db.close()
    assert lib.get(f"{API}/tags").json() == []                                 # unused tags are not listed


def test_search_can_filter_by_tag(lib):
    d1 = doc(lib, "Graph neural networks predict molecule properties.", "a.pdf")
    d2 = doc(lib, "Graph neural networks also model social networks.", "b.pdf")
    tag(lib, d1, "chemistry")
    hits = lib.post(f"{API}/search", json={"query": "graph neural networks", "tag": "Chemistry"}).json()["results"]
    assert {h["document_id"] for h in hits} == {d1}
    assert lib.post(f"{API}/search", json={"query": "graph neural networks", "tag": "-bad"}).status_code == 422
    assert lib.post(f"{API}/search", json={"query": "graph neural networks", "tag": "nope"}).json()["count"] == 0
    assert d2 not in {h["document_id"] for h in hits}
