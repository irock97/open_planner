import httpx

from app.search.mock import MockSearchProvider
from app.search.schemas import SearchRequest, SearchResult
from app.search.tavily import TavilySearchProvider


def test_mock_search_provider_returns_results():
    provider = MockSearchProvider(
        results=[SearchResult(title="Result", url="https://example.com", snippet="Snippet")]
    )

    response = provider.search(SearchRequest(query="test"))

    assert response.query == "test"
    assert response.results[0].url == "https://example.com"


def test_tavily_response_mapping():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Tavily Result",
                        "url": "https://example.com/a",
                        "content": "Short content",
                        "published_date": "2026-05-27",
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = TavilySearchProvider(api_key="secret", client=client)

    response = provider.search(SearchRequest(query="open planner", max_results=1))

    assert response.results[0].title == "Tavily Result"
    assert response.results[0].snippet == "Short content"
