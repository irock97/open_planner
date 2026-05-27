from app.search.schemas import SearchRequest, SearchResponse, SearchResult


class MockSearchProvider:
    name = "mock"

    def __init__(self, results: list[SearchResult] | None = None):
        self.results = results or []
        self.requests: list[SearchRequest] = []

    def search(self, request: SearchRequest) -> SearchResponse:
        self.requests.append(request)
        return SearchResponse(
            query=request.query,
            results=[result.model_copy() for result in self.results],
        )
