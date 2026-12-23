import math
import re
from datetime import datetime

from app.modules.research_engine.embeddings import cosine, tokenize

W_SEMANTIC, W_KEYWORD, W_CITATION, W_RECENCY = 0.55, 0.25, 0.12, 0.08


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def dedupe_key(p) -> str:
    return f"doi:{p.doi.lower()}" if p.doi else f"t:{normalize_title(p.title)}"


def keyword_score(query: str, title: str, abstract: str) -> float:
    q = set(tokenize(query))
    if not q:
        return 0.0
    title_t, abs_t = set(tokenize(title)), set(tokenize(abstract))
    return min(1.0, (len(q & title_t) * 1.5 + len(q & abs_t)) / (len(q) * 1.5))


def rank(query: str, query_vec: list[float], items: list[dict]) -> list[tuple[dict, float]]:
    """items: dicts with title, abstract, embedding, citation_count, year."""
    if not items:
        return []
    max_cit = max(i["citation_count"] for i in items) or 1
    this_year = datetime.now().year
    scored = []
    for i in items:
        sem = max(0.0, cosine(query_vec, i["embedding"]))
        kw = keyword_score(query, i["title"], i["abstract"])
        cit = math.log1p(i["citation_count"]) / math.log1p(max_cit)
        age = this_year - i["year"] if i["year"] else 15
        rec = max(0.0, 1 - age / 15)
        score = W_SEMANTIC * sem + W_KEYWORD * kw + W_CITATION * cit + W_RECENCY * rec
        scored.append((i, round(score, 6)))
    return sorted(scored, key=lambda t: t[1], reverse=True)
