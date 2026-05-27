from app.llm.fake import FakeLLMProvider
from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.llm.schemas import LLMMessage, LLMRequest


def test_fake_provider_returns_normalized_response():
    provider = FakeLLMProvider(parsed={"kind": "question"}, text="ok")

    response = provider.generate(
        LLMRequest(
            purpose="understand_request",
            messages=[LLMMessage(role="user", content="hello")],
        )
    )

    assert response.text == "ok"
    assert response.parsed == {"kind": "question"}
    assert response.raw["provider"] == "fake"


def test_openai_compatible_provider_keeps_deepseek_config():
    provider = OpenAICompatibleProvider(
        api_key="secret",
        base_url="https://api.deepseek.com",
        model="deepseek-chat",
    )

    assert provider.name == "openai_compatible"
    assert provider.model == "deepseek-chat"
    assert provider.base_url == "https://api.deepseek.com"
    assert provider.capabilities.supports_json_mode is True
