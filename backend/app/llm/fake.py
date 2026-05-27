from typing import Any

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse


class FakeLLMProvider:
    name = "fake"
    capabilities = LLMCapabilities(
        supports_structured_output=True,
        supports_json_mode=True,
    )

    def __init__(self, parsed: dict[str, Any] | None = None, text: str = ""):
        self.parsed = parsed
        self.text = text
        self.requests: list[LLMRequest] = []

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        return LLMResponse(
            text=self.text,
            parsed=self.parsed,
            raw={"provider": self.name},
        )
