import xml.etree.ElementTree as ET

import httpx

from app.core.config import settings
from app.modules.research_engine.providers.base import RawPaper

NS = {"a": "http://www.w3.org/2005/Atom", "ax": "http://arxiv.org/schemas/atom"}
API = "https://export.arxiv.org/api/query"


def _clean(text: str | None) -> str:
    return " ".join((text or "").split())


def parse_arxiv(xml_text: str) -> list[RawPaper]:
    root = ET.fromstring(xml_text)
    papers = []
    for e in root.findall("a:entry", NS):
        entry_id = _clean(e.findtext("a:id", namespaces=NS))
        pdf = None
        for link in e.findall("a:link", NS):
            if link.get("title") == "pdf":
                pdf = link.get("href")
        published = e.findtext("a:published", namespaces=NS) or ""
        papers.append(RawPaper(
            source="arxiv",
            external_id=entry_id.rsplit("/abs/", 1)[-1],
            title=_clean(e.findtext("a:title", namespaces=NS)),
            abstract=_clean(e.findtext("a:summary", namespaces=NS)),
            authors=[_clean(a.findtext("a:name", namespaces=NS)) for a in e.findall("a:author", NS)],
            year=int(published[:4]) if published[:4].isdigit() else None,
            url=entry_id, pdf_url=pdf,
            doi=_clean(e.findtext("ax:doi", namespaces=NS)) or None,
        ))
    return papers


class ArxivProvider:
    name = "arxiv"

    def search(self, query: str, limit: int) -> list[RawPaper]:
        params = {"search_query": f"all:{query}", "start": 0, "max_results": limit,
                  "sortBy": "relevance"}
        r = httpx.get(API, params=params, timeout=settings.http_timeout)
        r.raise_for_status()
        return parse_arxiv(r.text)
