from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.modules.library.models_folder import FolderDocument
from tests.library.conftest import API, upload

F = f"{API}/folders"


def mk(lib, name, parent_id=None):
    r = lib.post(F, json={"name": name, "parent_id": parent_id})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def doc(lib, text, name="d.pdf"):
    return upload(lib, pages=[text], name=name).json()["document"]["id"]


def test_create_nested_list_and_validation(lib):
    root = mk(lib, "Thesis")
    child = mk(lib, "Chapter 1", root)
    assert lib.post(F, json={"name": "thesis"}).status_code == 409           # case-insensitive sibling clash
    assert mk(lib, "Chapter 1", None)                                         # same name, different parent ok
    assert lib.post(F, json={"name": "x", "parent_id": 999}).status_code == 404
    assert lib.post(F, json={"name": ""}).status_code == 422
    assert lib.post(F, json={"name": "   "}).status_code == 422
    folders = {f["id"]: f for f in lib.get(F).json()}
    assert folders[child]["parent_id"] == root and len(folders) == 3
    assert lib.get(f"{F}/{child}").json()["name"] == "Chapter 1"
    assert lib.get(f"{F}/999").status_code == 404


def test_rename_move_and_cycle_protection(lib):
    a = mk(lib, "A")
    b = mk(lib, "B", a)
    c = mk(lib, "C", b)
    assert lib.patch(f"{F}/{a}", json={"parent_id": c}).status_code == 400   # into own descendant
    assert lib.patch(f"{F}/{a}", json={"parent_id": a}).status_code == 400   # into itself
    assert lib.patch(f"{F}/{c}", json={"parent_id": None}).json()["parent_id"] is None  # move to top
    assert lib.patch(f"{F}/{b}", json={"name": "B2"}).json()["name"] == "B2"
    other = mk(lib, "Other")
    assert lib.patch(f"{F}/{b}", json={"parent_id": other}).json()["parent_id"] == other
    mk(lib, "Dup", other)
    assert lib.patch(f"{F}/{b}", json={"name": "dup"}).status_code == 409


def test_add_remove_and_list_documents(lib):
    root, sub = mk(lib, "Root"), None
    sub = mk(lib, "Sub", root)
    d1, d2 = doc(lib, "First document about graphs."), doc(lib, "Second document about pasta.")
    r = lib.post(f"{F}/{root}/documents", json={"document_ids": [d1]}).json()
    assert r == {"added": 1, "already_present": 0}
    assert lib.post(f"{F}/{root}/documents", json={"document_ids": [d1]}).json()["already_present"] == 1
    lib.post(f"{F}/{sub}/documents", json={"document_ids": [d2, d1]})        # a document may be in many folders
    assert lib.post(f"{F}/{root}/documents", json={"document_ids": [d1, 999]}).status_code == 404
    assert lib.post(f"{F}/{root}/documents", json={"document_ids": []}).status_code == 422

    assert [d["id"] for d in lib.get(f"{F}/{root}/documents").json()] == [d1]
    both = {d["id"] for d in lib.get(f"{F}/{root}/documents?include_subfolders=true").json()}
    assert both == {d1, d2}
    counts = {f["id"]: f["document_count"] for f in lib.get(F).json()}
    assert counts == {root: 1, sub: 2}

    assert lib.delete(f"{F}/{sub}/documents/{d2}").status_code == 204
    assert lib.delete(f"{F}/{sub}/documents/{d2}").status_code == 404


def test_delete_folder_keeps_documents_and_delete_document_clears_links(lib):
    root = mk(lib, "Root")
    sub = mk(lib, "Sub", root)
    d1 = doc(lib, "Keep me around please.")
    lib.post(f"{F}/{sub}/documents", json={"document_ids": [d1]})
    assert lib.delete(f"{F}/{root}").status_code == 204                       # removes subfolders too
    assert lib.get(f"{F}/{sub}").status_code == 404
    assert lib.get(f"{API}/documents/{d1}").status_code == 200                # document survives

    other = mk(lib, "Other")
    lib.post(f"{F}/{other}/documents", json={"document_ids": [d1]})
    lib.delete(f"{API}/documents/{d1}")
    db = SessionLocal()
    try:
        assert db.scalar(select(func.count()).select_from(FolderDocument)) == 0
    finally:
        db.close()


def test_search_can_filter_by_folder(lib):
    root = mk(lib, "Root")
    sub = mk(lib, "Sub", root)
    d_in = doc(lib, "Graph neural networks predict molecule properties.", "in.pdf")
    d_out = doc(lib, "Graph neural networks also model social networks.", "out.pdf")
    lib.post(f"{F}/{sub}/documents", json={"document_ids": [d_in]})
    body = {"query": "graph neural networks", "folder_id": root}
    hits = lib.post(f"{API}/search", json=body).json()["results"]
    assert {h["document_id"] for h in hits} == {d_in}                         # subfolders included by default
    hits = lib.post(f"{API}/search", json={**body, "include_subfolders": False}).json()["results"]
    assert hits == []
    all_hits = lib.post(f"{API}/search", json={"query": "graph neural networks"}).json()["results"]
    assert {h["document_id"] for h in all_hits} == {d_in, d_out}
