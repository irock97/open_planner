from datetime import datetime

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    max_results: int = Field(default=5, gt=0)
    topic: str | None = None
    recency_days: int | None = Field(default=None, ge=0)


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    published_at: datetime | None = None
    source: str | None = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
