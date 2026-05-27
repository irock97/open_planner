from datetime import datetime

from pydantic import BaseModel


class SearchRequest(BaseModel):
    query: str
    max_results: int = 5
    topic: str | None = None
    recency_days: int | None = None


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    published_at: datetime | None = None
    source: str | None = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
