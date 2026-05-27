import httpx
import pytest
from pydantic import ValidationError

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
    response.results[0].title = "Mutated"
    assert provider.search(SearchRequest(query="test")).results[0].title == "Result"


def test_search_request_validates_bounds():
    with pytest.raises(ValidationError):
        SearchRequest(query="")
    with pytest.raises(ValidationError):
        SearchRequest(query="test", max_results=0)
    with pytest.raises(ValidationError):
        SearchRequest(query="test", recency_days=-1)


def test_tavily_response_mapping():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers.get("Authorization")
        captured["json"] = request.read().decode()
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Tavily Result",
                        "url": "https://example.com/a",
                        "content": "Short content",
                        "published_date": "2026-05-27",
                    },
                    {
                        "title": "Bad Date",
                        "url": "https://example.com/b",
                        "content": "Bad date content",
                        "published_date": "not-a-date",
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = TavilySearchProvider(api_key="secret", client=client)

    response = provider.search(
        SearchRequest(query="open planner", max_results=1, topic="news", recency_days=7)
    )

    assert captured["method"] == "POST"
    assert captured["url"] == "https://api.tavily.com/search"
    assert captured["authorization"] == "Bearer secret"
    assert '"api_key"' not in captured["json"]
    assert '"query":"open planner"' in captured["json"]
    assert '"max_results":1' in captured["json"]
    assert '"topic":"news"' in captured["json"]
    assert '"days":7' in captured["json"]
    assert response.results[0].title == "Tavily Result"
    assert response.results[0].snippet == "Short content"
    assert response.results[0].source == "tavily"
    assert response.results[0].published_at is not None
    assert response.results[1].published_at is None


def test_tavily_raises_for_http_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "unauthorized"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = TavilySearchProvider(api_key="secret", client=client)

    with pytest.raises(httpx.HTTPStatusError):
        provider.search(SearchRequest(query="open planner"))
