import pytest
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.modules.library.chunking import chunk_text
from app.modules.library.models_chunk import Chunk
from tests.library.conftest import API, upload

SENT = "This is sentence number {} about graph neural networks and molecules."


def _pages(n_sentences, per_page=15):
    sents = [SENT.format(i) for i in range(n_sentences)]
    return [" ".join(sents[i:i + per_page]) for i in range(0, len(sents), per_page)]


def test_chunker_sizes_overlap_and_pages():
    pages = _pages(60)
    chunks = chunk_text(pages, target_words=60, overlap_words=20)
    assert len(chunks) > 3
    assert [c["idx"] for c in chunks] == list(range(len(chunks)))
    assert all(c["word_count"] <= 90 for c in chunks)
    # overlap: consecutive chunks share at least one sentence
    for a, b in zip(chunks, chunks[1:]):
        last_sentence = a["text"].split(". ")[-1][:30]
        assert last_sentence in b["text"]
    assert chunks[0]["page_start"] == 1 and chunks[-1]["page_end"] == len(pages)
    # every sentence appears somewhere
    joined = " ".join(c["text"] for c in chunks)
    assert all(SENT.format(i) in joined for i in range(60))


def test_chunker_no_overlap_and_oversized_sentence():
    chunks = chunk_text([" ".join(["word"] * 500) + "."], target_words=100, overlap_words=0)
    assert [c["word_count"] for c in chunks] == [100] * 5
    assert chunk_text([""], 50, 10) == []
    assert chunk_text([], 50, 10) == []
    with pytest.raises(ValueError):
        chunk_text(["x"], target_words=5)


def test_chunker_short_document_single_chunk():
    [c] = chunk_text(["Just one short sentence here."], 200, 40)
    assert c["text"] == "Just one short sentence here." and c["word_count"] == 5


def test_pipeline_creates_chunks_and_reprocess_is_idempotent(lib, monkeypatch):
    monkeypatch.setenv("LIBRARY_CHUNK_WORDS", "60")
    monkeypatch.setenv("LIBRARY_CHUNK_OVERLAP", "10")
    doc = upload(lib, pages=_pages(45, per_page=15)).json()["document"]
    got = lib.get(f"{API}/documents/{doc['id']}").json()
    assert got["status"] == "ready" and got["meta"]["chunk_count"] > 2

    chunks = lib.get(f"{API}/documents/{doc['id']}/chunks").json()
    assert len(chunks) == got["meta"]["chunk_count"]
    assert chunks[0]["idx"] == 0 and chunks[0]["page_start"] == 1
    assert len(lib.get(f"{API}/documents/{doc['id']}/chunks?limit=2").json()) == 2
    assert lib.get(f"{API}/documents/{doc['id']}/chunks?offset=1&limit=1").json()[0]["idx"] == 1

    lib.post(f"{API}/documents/{doc['id']}/reprocess")
    assert len(lib.get(f"{API}/documents/{doc['id']}/chunks").json()) == len(chunks)  # no duplicates


def test_delete_document_removes_chunks(lib):
    doc = upload(lib, pages=_pages(20)).json()["document"]
    db = SessionLocal()
    try:
        assert db.scalar(select(func.count()).select_from(Chunk)) > 0
        lib.delete(f"{API}/documents/{doc['id']}")
        assert db.scalar(select(func.count()).select_from(Chunk)) == 0
    finally:
        db.close()
    assert lib.get(f"{API}/documents/{doc['id']}/chunks").status_code == 404
