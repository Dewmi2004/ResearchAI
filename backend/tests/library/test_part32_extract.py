from app.modules.library.step_extract import clean_page_text
from tests.library.conftest import API, upload
from tests.library.pdfgen import make_pdf


def test_clean_page_text():
    raw = "Intro line one\ncontinues here.\n\nSecond para with infor-\nmation split.  Extra   spaces."
    assert clean_page_text(raw) == (
        "Intro line one continues here.\n\nSecond para with information split. Extra spaces.")


def test_extracts_text_pages_and_title(lib):
    r = upload(lib, pages=["Graph neural networks are widely used.", "Page two discusses molecules."],
               pdf_title="Graphs and Molecules")
    doc = lib.get(f"{API}/documents/{r.json()['document']['id']}").json()
    assert doc["status"] == "ready" and doc["page_count"] == 2
    assert doc["title"] == "Graphs and Molecules" and doc["meta"]["title_source"] == "pdf"
    assert doc["meta"]["pdf_info"]["title"] == "Graphs and Molecules"

    full = lib.get(f"{API}/documents/{doc['id']}/text").json()
    assert "Graph neural networks" in full["text"] and "molecules" in full["text"]
    p2 = lib.get(f"{API}/documents/{doc['id']}/text?page=2").json()
    assert p2["page"] == 2 and "molecules" in p2["text"] and "Graph neural" not in p2["text"]
    assert lib.get(f"{API}/documents/{doc['id']}/text?page=3").status_code == 404
    assert lib.get(f"{API}/documents/{doc['id']}/text?page=0").status_code == 422


def test_title_falls_back_to_first_line_and_user_title_wins(lib):
    d1 = upload(lib, pages=["A Study of Things\nbody text follows here."]).json()["document"]
    assert lib.get(f"{API}/documents/{d1['id']}").json()["title"] == "A Study of Things"
    d2 = upload(lib, pages=["Another unique body."], title="Chosen By User").json()["document"]
    got = lib.get(f"{API}/documents/{d2['id']}").json()
    assert got["title"] == "Chosen By User" and got["meta"]["title_source"] == "user"


def test_scanned_pdf_fails_cleanly(lib):
    doc = upload(lib, pages=[""]).json()["document"]
    got = lib.get(f"{API}/documents/{doc['id']}").json()
    assert got["status"] == "failed" and "No extractable text" in got["error"]
    assert lib.get(f"{API}/documents/{doc['id']}/text").status_code == 409


def test_corrupt_pdf_fails_cleanly(lib):
    r = lib.post(f"{API}/documents", files={"file": ("bad.pdf", b"%PDF-1.4 not really a pdf", "application/pdf")})
    got = lib.get(f"{API}/documents/{r.json()['document']['id']}").json()
    assert got["status"] == "failed" and got["error"].startswith("extract:")
