import json

from openai import OpenAI

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse, LLMUsage


class OpenAICompatibleProvider:
    name = "openai_compatible"
    capabilities = LLMCapabilities(supports_json_mode=True)

    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def generate(self, request: LLMRequest) -> LLMResponse:
        kwargs = {
            "model": self.model,
            "messages": [message.model_dump() for message in request.messages],
            "temperature": request.temperature,
        }
        if request.max_tokens is not None:
            kwargs["max_tokens"] = request.max_tokens
        if request.response_schema is not None:
            kwargs["response_format"] = self._response_format(request.response_schema)

        response = self.client.chat.completions.create(**kwargs)
        text = response.choices[0].message.content or ""
        return LLMResponse(
            text=text,
            parsed=_parse_json(text) if request.response_schema is not None else None,
            raw=response.model_dump(),
            usage=_normalize_usage(response.usage),
            finish_reason=response.choices[0].finish_reason,
        )

    def _response_format(self, response_schema: dict) -> dict:
        return {"type": "json_object"}


def _parse_json(text: str) -> dict | None:
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _normalize_usage(usage: object | None) -> LLMUsage | None:
    if usage is None:
        return None
    return LLMUsage(
        input_tokens=getattr(usage, "prompt_tokens", None),
        output_tokens=getattr(usage, "completion_tokens", None),
        total_tokens=getattr(usage, "total_tokens", None),
    )
