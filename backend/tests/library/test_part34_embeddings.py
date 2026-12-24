from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.modules.library.models_embedding import ChunkEmbedding
from app.modules.research_engine.embeddings import DIM
from tests.library.conftest import API, upload

TEXT = "Graph neural networks predict molecular properties. They learn from atoms and bonds."


def test_embeddings_created_per_chunk(lib):
    doc = upload(lib, pages=[TEXT]).json()["document"]
    got = lib.get(f"{API}/documents/{doc['id']}").json()
    assert got["status"] == "ready" and got["meta"]["embedded_chunks"] == got["meta"]["chunk_count"]

    stats = lib.get(f"{API}/embeddings/stats").json()
    assert stats["chunks"] == stats["embedded"] == got["meta"]["chunk_count"]
    assert stats["models"][0]["dim"] == DIM and stats["models"][0]["model"] == stats["active_model"]


def test_reembed_and_reprocess_do_not_duplicate(lib):
    doc = upload(lib, pages=[TEXT]).json()["document"]
    r = lib.post(f"{API}/documents/{doc['id']}/reembed").json()
    assert r["embedded"] >= 1
    lib.post(f"{API}/documents/{doc['id']}/reprocess")
    stats = lib.get(f"{API}/embeddings/stats").json()
    assert stats["chunks"] == stats["embedded"]
    assert lib.post(f"{API}/documents/999/reembed").status_code == 404


def test_delete_removes_embeddings(lib):
    doc = upload(lib, pages=[TEXT]).json()["document"]
    lib.delete(f"{API}/documents/{doc['id']}")
    db = SessionLocal()
    try:
        assert db.scalar(select(func.count()).select_from(ChunkEmbedding)) == 0
    finally:
        db.close()
    assert lib.get(f"{API}/embeddings/stats").json()["embedded"] == 0
