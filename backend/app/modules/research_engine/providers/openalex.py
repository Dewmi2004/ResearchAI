import httpx

from app.core.config import settings
from app.modules.research_engine.providers.base import RawPaper

API = "https://api.openalex.org/works"


def _abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    slots: dict[int, str] = {}
    for word, positions in inv.items():
        for p in positions:
            slots[p] = word
    return " ".join(slots[i] for i in sorted(slots))


def parse_openalex(data: dict) -> list[RawPaper]:
    papers = []
    for w in data.get("results", []):
        doi = (w.get("doi") or "").replace("https://doi.org/", "") or None
        loc = w.get("best_oa_location") or {}
        papers.append(RawPaper(
            source="openalex",
            external_id=(w.get("id") or "").rsplit("/", 1)[-1],
            title=w.get("display_name") or w.get("title") or "",
            abstract=_abstract(w.get("abstract_inverted_index")),
            authors=[a["author"]["display_name"] for a in w.get("authorships", [])
                     if a.get("author", {}).get("display_name")],
            year=w.get("publication_year"),
            url=w.get("doi") or w.get("id"),
            pdf_url=loc.get("pdf_url"),
            doi=doi,
            citation_count=w.get("cited_by_count") or 0,
        ))
    return papers


class OpenAlexProvider:
    name = "openalex"

    def search(self, query: str, limit: int) -> list[RawPaper]:
        params = {"search": query, "per-page": min(limit, 100)}
        if settings.contact_email:
            params["mailto"] = settings.contact_email
        r = httpx.get(API, params=params, timeout=settings.http_timeout)
        r.raise_for_status()
        return parse_openalex(r.json())
