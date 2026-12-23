from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    sources: list[str] = Field(default_factory=lambda: ["arxiv", "openalex"])
    max_results: int = Field(default=20, ge=1, le=100)


class PaperOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    external_id: str
    title: str
    abstract: str
    authors: list[str]
    year: int | None
    url: str | None
    pdf_url: str | None
    doi: str | None
    citation_count: int
    bookmarked: bool


class ResultOut(BaseModel):
    rank: int
    score: float
    paper: PaperOut


class QueryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    query: str
    sources: list[str]
    max_results: int
    status: str
    error: str | None
    created_at: datetime
    completed_at: datetime | None


class QueryDetail(QueryOut):
    summary: dict | None = None
    results: list[ResultOut] = []


class BookmarkUpdate(BaseModel):
    bookmarked: bool
