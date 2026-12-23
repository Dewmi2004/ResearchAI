"""Ingestion step: extract text from the stored PDF (pypdf, pure Python, no OCR)."""
import re

from pypdf import PdfReader

NAME = "extract"
ORDER = 10
REQUIRED = True


def clean_page_text(raw: str) -> str:
    t = raw.replace("\r\n", "\n").replace("\r", "\n").replace("\f", " ")
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)          # re-join words hyphenated across lines
    t = re.sub(r"[ \t]+", " ", t)
    paras = [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", t)]
    return "\n\n".join(p for p in paras if p)


def extract_pages(path: str) -> tuple[list[str], list[str], dict]:
    """Returns (cleaned page texts, raw page texts, pdf info dict)."""
    reader = PdfReader(path)
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("PDF is password protected")
    raw = [(p.extract_text() or "") for p in reader.pages]
    info = {}
    if reader.metadata:
        for key in ("title", "author", "subject"):
            val = getattr(reader.metadata, key, None)
            if val:
                info[key] = str(val).strip()
    return [clean_page_text(r) for r in raw], raw, info


def _first_line(raw_pages: list[str]) -> str | None:
    for raw in raw_pages:
        for line in raw.splitlines():
            if line.strip():
                return line.strip()[:200]
    return None


def run(db, doc) -> None:
    pages, raw, info = extract_pages(doc.storage_path)
    if not "".join(pages).strip():
        raise ValueError("No extractable text (scanned PDF? OCR is not supported)")
    doc.text = "\f".join(pages)  # form feed separates pages
    doc.page_count = len(pages)
    meta = dict(doc.meta or {})
    meta["pdf_info"] = info
    if not doc.title:
        doc.title = info.get("title") or _first_line(raw)
        meta["title_source"] = "pdf"
    doc.meta = meta
