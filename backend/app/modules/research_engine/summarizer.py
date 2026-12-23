import re
from collections import Counter

from app.modules.research_engine.embeddings import tokenize


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 40]


def summarize(query: str, papers: list[dict], top_n: int = 5, themes_n: int = 8) -> dict:
    """Extractive summary: top-frequency sentences + keyword themes. No LLM required."""
    q_terms = set(tokenize(query))
    freq: Counter = Counter()
    for p in papers:
        freq.update(tokenize(p["title"] + " " + p["abstract"]))
    themes = [w for w, _ in freq.most_common(themes_n * 3) if w not in q_terms][:themes_n]

    cands = []
    for p in papers[:10]:
        for s in _sentences(p["abstract"]):
            toks = tokenize(s)
            if not toks:
                continue
            score = sum(freq[t] for t in toks) / len(toks) + 2 * len(q_terms & set(toks))
            cands.append((score, s, p["id"]))
    cands.sort(reverse=True)
    seen, picked = set(), []
    for _, s, pid in cands:
        if s in seen:
            continue
        seen.add(s)
        picked.append({"sentence": s, "paper_id": pid})
        if len(picked) == top_n:
            break
    years = [p["year"] for p in papers if p["year"]]
    return {
        "paper_count": len(papers),
        "year_range": [min(years), max(years)] if years else None,
        "themes": themes,
        "key_sentences": picked,
    }
