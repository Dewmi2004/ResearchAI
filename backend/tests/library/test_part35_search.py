from tests.library.conftest import API, upload

GNN = ("Graph neural networks predict molecular properties from atoms and bonds. "
       "Message passing lets each node aggregate information from neighbouring atoms.")
PASTA = ("Cooking pasta at high altitude takes longer because water boils at a lower temperature. "
         "Chefs add more salt and extend the cooking time.")
TRANSFORMER = ("Transformers use attention to model long range dependencies in protein sequences. "
               "Folding accuracy improved dramatically with large language models.")


def _seed(lib):
    ids = {}
    for key, text in (("gnn", GNN), ("pasta", PASTA), ("tf", TRANSFORMER)):
        ids[key] = upload(lib, pages=[text], name=f"{key}.pdf").json()["document"]["id"]
    return ids


def search(lib, **body):
    return lib.post(f"{API}/search", json=body)


def test_relevant_document_ranks_first(lib):
    ids = _seed(lib)
    r = search(lib, query="graph neural networks for molecules").json()
    assert r["count"] >= 1 and r["results"][0]["document_id"] == ids["gnn"]
    top = r["results"][0]
    assert top["page_start"] == 1 and top["filename"] == "gnn.pdf"
    assert 0 < top["score"] <= 1 and "atoms" in top["text"]
    scores = [h["score"] for h in r["results"]]
    assert scores == sorted(scores, reverse=True)

    r2 = search(lib, query="boiling pasta altitude salt").json()
    assert r2["results"][0]["document_id"] == ids["pasta"]


def test_top_k_min_score_and_document_filter(lib):
    ids = _seed(lib)
    assert search(lib, query="neural networks attention pasta", top_k=1).json()["count"] == 1
    assert search(lib, query="graph neural networks", min_score=0.99).json()["count"] == 0
    only = search(lib, query="graph neural networks", document_ids=[ids["pasta"]]).json()
    assert all(h["document_id"] == ids["pasta"] for h in only["results"])


def test_max_per_document(lib, monkeypatch):
    monkeypatch.setenv("LIBRARY_CHUNK_WORDS", "25")
    monkeypatch.setenv("LIBRARY_CHUNK_OVERLAP", "0")
    long_text = " ".join(f"Graph neural networks sentence {i} describes molecule learning." for i in range(12))
    upload(lib, pages=[long_text], name="long.pdf")
    hits = search(lib, query="graph neural networks molecule", max_per_document=2, top_k=10).json()
    assert hits["count"] == 2


def test_empty_library_and_validation(lib):
    assert search(lib, query="anything at all").json() == {
        "query": "anything at all", "model": search(lib, query="anything at all").json()["model"],
        "count": 0, "results": []}
    assert search(lib, query="x").status_code == 422
    assert search(lib, query="valid query", top_k=0).status_code == 422


def test_only_ready_documents_are_searched(lib):
    upload(lib, pages=[""], name="scanned.pdf")  # fails extraction
    assert search(lib, query="anything at all").json()["count"] == 0
