from typing import Any, Literal

from pydantic import BaseModel, Field


class LLMCapabilities(BaseModel):
    supports_structured_output: bool = False
    supports_json_mode: bool = False
    supports_tool_calling: bool = False
    supports_streaming: bool = False


class LLMMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class LLMRequest(BaseModel):
    purpose: Literal["understand_request", "plan_steps", "respond", "repair_json"]
    messages: list[LLMMessage]
    response_schema: dict[str, Any] | None = None
    temperature: float = 0.2
    max_tokens: int | None = None


class LLMResponse(BaseModel):
    text: str
    parsed: dict[str, Any] | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
    usage: LLMUsage | None = None
    finish_reason: str | None = None
