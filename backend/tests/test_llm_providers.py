from app.llm.fake import FakeLLMProvider
from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.llm.openai_provider import OpenAIProvider
from app.llm.schemas import LLMMessage, LLMRequest


class FakeUsage:
    prompt_tokens = 3
    completion_tokens = 4
    total_tokens = 7


class FakeMessage:
    def __init__(self, content: str):
        self.content = content


class FakeChoice:
    def __init__(self, content: str, finish_reason: str = "stop"):
        self.message = FakeMessage(content)
        self.finish_reason = finish_reason


class FakeOpenAIResponse:
    def __init__(self, content: str):
        self.choices = [FakeChoice(content)]
        self.usage = FakeUsage()

    def model_dump(self):
        return {"fake": "openai-response"}


class FakeOpenAICompletions:
    def __init__(self, content: str):
        self.content = content
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return FakeOpenAIResponse(self.content)


class FakeOpenAIClient:
    def __init__(self, content: str):
        self.chat = type("Chat", (), {})()
        self.chat.completions = FakeOpenAICompletions(content)


class FakeAnthropicUsage:
    def __init__(self, input_tokens=None, output_tokens=None):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens


class FakeAnthropicBlock:
    type = "text"

    def __init__(self, text: str):
        self.text = text


class FakeAnthropicResponse:
    def __init__(self, content: str, usage):
        self.content = [FakeAnthropicBlock(content)]
        self.usage = usage
        self.stop_reason = "end_turn"

    def model_dump(self):
        return {"fake": "anthropic-response"}


class FakeAnthropicMessages:
    def __init__(self, content: str, usage):
        self.content = content
        self.usage = usage
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return FakeAnthropicResponse(self.content, self.usage)


class FakeAnthropicClient:
    def __init__(self, content: str, usage):
        self.messages = FakeAnthropicMessages(content, usage)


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
    assert provider.requests[0].purpose == "understand_request"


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
    assert provider.capabilities.supports_structured_output is False


def test_openai_compatible_provider_uses_json_mode_without_schema_enforcement():
    provider = OpenAICompatibleProvider(
        api_key="secret",
        base_url="https://api.deepseek.com",
        model="deepseek-chat",
    )
    provider.client = FakeOpenAIClient(content='{"kind": "question"}')

    response = provider.generate(
        LLMRequest(
            purpose="understand_request",
            messages=[LLMMessage(role="user", content="hello")],
            response_schema={"type": "object", "properties": {"kind": {"type": "string"}}},
        )
    )

    kwargs = provider.client.chat.completions.kwargs
    assert kwargs["response_format"] == {"type": "json_object"}
    assert "max_tokens" not in kwargs
    assert response.parsed == {"kind": "question"}
    assert response.usage is not None
    assert response.usage.total_tokens == 7


def test_openai_provider_uses_json_schema_response_format():
    provider = OpenAIProvider(api_key="secret", model="gpt-4.1-mini")
    provider.client = FakeOpenAIClient(content='{"kind": "question"}')
    schema = {
        "type": "object",
        "properties": {
            "kind": {"type": "string"},
            "optional": {"type": "string", "default": "x"},
        },
        "required": ["kind"],
    }

    provider.generate(
        LLMRequest(
            purpose="understand_request",
            messages=[LLMMessage(role="user", content="hello")],
            response_schema=schema,
            max_tokens=200,
        )
    )

    kwargs = provider.client.chat.completions.kwargs
    assert kwargs["max_tokens"] == 200
    strict_schema = kwargs["response_format"]["json_schema"]["schema"]
    assert kwargs["response_format"] == {
        "type": "json_schema",
        "json_schema": {
            "name": "open_planner_response",
            "schema": strict_schema,
            "strict": True,
        },
    }
    assert strict_schema["additionalProperties"] is False
    assert set(strict_schema["required"]) == {"kind", "optional"}
    assert "default" not in strict_schema["properties"]["optional"]


def test_anthropic_provider_adds_json_instruction_and_normalizes_usage():
    from app.llm.anthropic_provider import AnthropicProvider

    provider = AnthropicProvider(api_key="secret", model="claude-test")
    provider.client = FakeAnthropicClient(
        content='{"kind": "question"}',
        usage=FakeAnthropicUsage(input_tokens=5, output_tokens=6),
    )

    response = provider.generate(
        LLMRequest(
            purpose="understand_request",
            messages=[
                LLMMessage(role="system", content="You are concise."),
                LLMMessage(role="user", content="hello"),
            ],
            response_schema={"type": "object"},
        )
    )

    kwargs = provider.client.messages.kwargs
    assert kwargs["system"].startswith("You are concise.")
    assert "Return only a valid JSON object" in kwargs["system"]
    assert kwargs["messages"] == [{"role": "user", "content": "hello"}]
    assert response.parsed == {"kind": "question"}
    assert response.usage is not None
    assert response.usage.total_tokens == 11


def test_anthropic_provider_does_not_fabricate_missing_usage():
    from app.llm.anthropic_provider import AnthropicProvider

    provider = AnthropicProvider(api_key="secret", model="claude-test")
    provider.client = FakeAnthropicClient(content="ok", usage=FakeAnthropicUsage())

    response = provider.generate(
        LLMRequest(
            purpose="respond",
            messages=[LLMMessage(role="user", content="hello")],
        )
    )

    assert response.usage is None
