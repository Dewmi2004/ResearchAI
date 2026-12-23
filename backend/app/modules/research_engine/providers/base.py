from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class RawPaper:
    source: str
    external_id: str
    title: str
    abstract: str = ""
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    url: str | None = None
    pdf_url: str | None = None
    doi: str | None = None
    citation_count: int = 0


class SearchProvider(Protocol):
    name: str

    def search(self, query: str, limit: int) -> list[RawPaper]: ...
