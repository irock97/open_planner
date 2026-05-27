from typing import Protocol

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse


class LLMProvider(Protocol):
    name: str
    capabilities: LLMCapabilities

    def generate(self, request: LLMRequest) -> LLMResponse:
        raise NotImplementedError
