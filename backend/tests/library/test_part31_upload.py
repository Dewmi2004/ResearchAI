import os

from tests.library.conftest import API, upload
from tests.library.pdfgen import make_pdf


def test_upload_list_get_download_delete(lib):
    r = upload(lib, name="paper one.pdf", title="My Title")
    assert r.status_code == 201
    body = r.json()
    assert body["duplicate"] is False
    doc = body["document"]
    assert doc["filename"] == "paper one.pdf" and doc["title"] == "My Title"
    assert doc["meta"]["title_source"] == "user"

    got = lib.get(f"{API}/documents/{doc['id']}").json()  # background pipeline already ran
    assert got["status"] == "ready" and got["error"] is None
    assert got["size_bytes"] == len(make_pdf(["Hello world. This is a test document."])) or got["size_bytes"] > 0

    assert [d["id"] for d in lib.get(f"{API}/documents").json()] == [doc["id"]]
    assert lib.get(f"{API}/documents?q=paper").json()[0]["id"] == doc["id"]
    assert lib.get(f"{API}/documents?q=zzz").json() == []
    assert lib.get(f"{API}/documents?status=failed").json() == []

    dl = lib.get(f"{API}/documents/{doc['id']}/file")
    assert dl.status_code == 200 and dl.content.startswith(b"%PDF-")

    assert lib.post(f"{API}/documents/{doc['id']}/reprocess").status_code == 202
    assert lib.get(f"{API}/documents/{doc['id']}").json()["status"] == "ready"

    assert lib.delete(f"{API}/documents/{doc['id']}").status_code == 204
    assert lib.get(f"{API}/documents/{doc['id']}").status_code == 404


def test_delete_removes_stored_file(lib, tmp_path):
    doc = upload(lib).json()["document"]
    files = list((tmp_path / "library").glob("*.pdf"))
    assert len(files) == 1
    lib.delete(f"{API}/documents/{doc['id']}")
    assert not list((tmp_path / "library").glob("*.pdf"))


def test_rejects_non_pdf_empty_and_oversize(lib, monkeypatch):
    r = lib.post(f"{API}/documents", files={"file": ("a.txt", b"just text", "text/plain")})
    assert r.status_code == 415
    r = lib.post(f"{API}/documents", files={"file": ("a.pdf", b"", "application/pdf")})
    assert r.status_code == 400
    monkeypatch.setenv("LIBRARY_MAX_MB", "0.0001")  # ~100 bytes
    assert upload(lib).status_code == 413


def test_not_found_paths(lib):
    for path in ("/documents/999", "/documents/999/file"):
        assert lib.get(API + path).status_code == 404
    assert lib.post(f"{API}/documents/999/reprocess").status_code == 404
    assert lib.delete(f"{API}/documents/999").status_code == 404
