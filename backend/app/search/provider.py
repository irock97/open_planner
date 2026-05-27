from typing import Protocol

from app.search.schemas import SearchRequest, SearchResponse


class SearchProvider(Protocol):
    name: str

    def search(self, request: SearchRequest) -> SearchResponse:
        ...
