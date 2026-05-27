from datetime import datetime
from typing import Any

import httpx

from app.search.schemas import SearchRequest, SearchResponse, SearchResult


class TavilySearchProvider:
    name = "tavily"
    endpoint = "https://api.tavily.com/search"

    def __init__(self, api_key: str, client: httpx.Client | None = None):
        self.api_key = api_key
        self._owns_client = client is None
        self.client = client or httpx.Client(timeout=30.0)

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def __enter__(self) -> "TavilySearchProvider":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def search(self, request: SearchRequest) -> SearchResponse:
        payload: dict[str, Any] = {
            "query": request.query,
            "max_results": request.max_results,
        }
        if request.topic is not None:
            payload["topic"] = request.topic
        if request.recency_days is not None:
            payload["days"] = request.recency_days

        response = self.client.post(
            self.endpoint,
            json=payload,
            headers={"Authorization": f"Bearer {self.api_key}"},
        )
        response.raise_for_status()
        data = response.json()

        return SearchResponse(
            query=request.query,
            results=[self._map_result(result) for result in data.get("results", [])],
        )

    def _map_result(self, result: dict[str, Any]) -> SearchResult:
        return SearchResult(
            title=result.get("title", ""),
            url=result.get("url", ""),
            snippet=result.get("content", ""),
            published_at=self._parse_published_at(result.get("published_date")),
            source=self.name,
        )

    def _parse_published_at(self, value: str | None) -> datetime | None:
        if value is None:
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
