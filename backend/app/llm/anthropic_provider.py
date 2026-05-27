import json

from anthropic import Anthropic

from app.llm.schemas import LLMCapabilities, LLMMessage, LLMRequest, LLMResponse, LLMUsage


class AnthropicProvider:
    name = "anthropic"
    capabilities = LLMCapabilities(supports_json_mode=True)

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        self.client = Anthropic(api_key=api_key)

    def generate(self, request: LLMRequest) -> LLMResponse:
        system, messages = _split_system_messages(request.messages)
        kwargs = {
            "model": self.model,
            "messages": [message.model_dump() for message in messages],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens or 1024,
        }
        if system:
            kwargs["system"] = system
        if request.response_schema is not None:
            kwargs["system"] = _with_json_instruction(kwargs.get("system"))

        response = self.client.messages.create(**kwargs)
        text = "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )
        return LLMResponse(
            text=text,
            parsed=_parse_json(text) if request.response_schema is not None else None,
            raw=response.model_dump(),
            usage=_normalize_usage(response.usage),
            finish_reason=response.stop_reason,
        )


def _split_system_messages(messages: list[LLMMessage]) -> tuple[str | None, list[LLMMessage]]:
    system_parts = [message.content for message in messages if message.role == "system"]
    chat_messages = [message for message in messages if message.role != "system"]
    return ("\n\n".join(system_parts) or None, chat_messages)


def _with_json_instruction(system: str | None) -> str:
    instruction = "Return only a valid JSON object. Do not include markdown fences."
    if system:
        return f"{system}\n\n{instruction}"
    return instruction


def _parse_json(text: str) -> dict | None:
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _normalize_usage(usage: object | None) -> LLMUsage | None:
    if usage is None:
        return None
    input_tokens = getattr(usage, "input_tokens", None)
    output_tokens = getattr(usage, "output_tokens", None)
    if input_tokens is None and output_tokens is None:
        return None
    return LLMUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=(input_tokens or 0) + (output_tokens or 0),
    )
