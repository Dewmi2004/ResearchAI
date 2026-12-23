import re


def _key(paper) -> str:
    first = (paper.authors[0].split()[-1] if paper.authors else "anon").lower()
    first = re.sub(r"[^a-z]", "", first) or "anon"
    return f"{first}{paper.year or 'nd'}{paper.id}"


def _esc(s: str) -> str:
    return s.replace("{", "\\{").replace("}", "\\}")


def to_bibtex(papers) -> str:
    out = []
    for p in papers:
        fields = [f"  title = {{{_esc(p.title)}}}",
                  f"  author = {{{' and '.join(p.authors)}}}"]
        if p.year:
            fields.append(f"  year = {{{p.year}}}")
        if p.doi:
            fields.append(f"  doi = {{{p.doi}}}")
        if p.url:
            fields.append(f"  url = {{{p.url}}}")
        out.append(f"@article{{{_key(p)},\n" + ",\n".join(fields) + "\n}")
    return "\n\n".join(out) + "\n"
