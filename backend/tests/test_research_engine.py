from app.modules.research_engine.providers.arxiv import parse_arxiv
from app.modules.research_engine.providers.openalex import parse_openalex
from app.modules.research_engine.embeddings import HashingEmbedder, cosine
from app.modules.research_engine.summarizer import summarize

BASE = "/api/v1/research"

ARXIV_XML = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
<entry><id>http://arxiv.org/abs/2401.0001v1</id><published>2024-01-02T00:00:00Z</published>
<title>  A   Title
 here </title><summary> Some abstract. </summary>
<author><name>Ada Lovelace</name></author>
<link title="pdf" href="http://arxiv.org/pdf/2401.0001v1"/>
<arxiv:doi>10.1/x</arxiv:doi></entry></feed>"""


def test_parse_arxiv():
    [p] = parse_arxiv(ARXIV_XML)
    assert p.title == "A Title here" and p.year == 2024
    assert p.external_id == "2401.0001v1" and p.pdf_url.endswith("2401.0001v1")
    assert p.doi == "10.1/x" and p.authors == ["Ada Lovelace"]


def test_parse_openalex_rebuilds_abstract():
    data = {"results": [{"id": "https://openalex.org/W9", "display_name": "T", "doi": "https://doi.org/10.2/y",
                         "abstract_inverted_index": {"hello": [0], "world": [1]},
                         "authorships": [{"author": {"display_name": "A B"}}],
                         "publication_year": 2022, "cited_by_count": 7}]}
    [p] = parse_openalex(data)
    assert p.abstract == "hello world" and p.doi == "10.2/y" and p.external_id == "W9"
    assert p.citation_count == 7


def test_embedder_similarity():
    e = HashingEmbedder()
    a, b, c = (e.embed(t) for t in ("graph neural networks", "graph neural network models", "cooking pasta"))
    assert cosine(a, b) > cosine(a, c)


def test_summarizer_handles_empty():
    assert summarize("x", [])["paper_count"] == 0


def test_full_flow(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert "arxiv" in client.get(f"{BASE}/sources").json()["sources"]

    r = client.post(f"{BASE}/queries", json={"query": "graph neural networks molecules",
                                            "sources": ["arxiv", "openalex", "broken"]})
    assert r.status_code == 202
    qid = r.json()["id"]

    q = client.get(f"{BASE}/queries/{qid}").json()  # background task already ran in TestClient
    assert q["status"] == "completed"
    assert "broken" in q["error"]  # partial failure reported, search still succeeded
    titles = [x["paper"]["title"] for x in q["results"]]
    assert len(titles) == 3  # DOI duplicate merged (4 raw -> 3 unique)
    assert "pasta" not in titles[0].lower()  # relevant paper ranked first
    assert [x["rank"] for x in q["results"]] == [1, 2, 3]
    assert q["summary"]["paper_count"] == 3

    assert client.get(f"{BASE}/queries/{qid}/results").status_code == 200
    assert "themes" in client.get(f"{BASE}/queries/{qid}/summary").json()
    assert client.get(f"{BASE}/queries").json()[0]["id"] == qid

    bib = client.get(f"{BASE}/queries/{qid}/export?format=bibtex")
    assert bib.text.count("@article") == 3
    assert len(client.get(f"{BASE}/queries/{qid}/export?format=json").json()) == 3

    pid = q["results"][0]["paper"]["id"]
    assert client.patch(f"{BASE}/papers/{pid}", json={"bookmarked": True}).json()["bookmarked"] is True
    assert client.get(f"{BASE}/papers/{pid}").json()["id"] == pid

    assert client.delete(f"{BASE}/queries/{qid}").status_code == 204
    assert client.get(f"{BASE}/queries/{qid}").status_code == 404


def test_validation_and_errors(client):
    assert client.post(f"{BASE}/queries", json={"query": "ab"}).status_code == 422
    assert client.post(f"{BASE}/queries", json={"query": "valid query", "sources": ["nope"]}).status_code == 422
    assert client.get(f"{BASE}/papers/99999").status_code == 404
    assert client.get(f"{BASE}/queries/99999/summary").status_code == 404


def test_all_providers_fail_marks_failed(client):
    r = client.post(f"{BASE}/queries", json={"query": "anything here", "sources": ["broken"]})
    q = client.get(f"{BASE}/queries/{r.json()['id']}").json()
    assert q["status"] == "failed" and "boom" in q["error"]
    assert client.get(f"{BASE}/queries/{q['id']}/summary").status_code == 409
