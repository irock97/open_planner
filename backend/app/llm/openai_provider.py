from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.llm.schemas import LLMCapabilities
from app.llm.strict_schema import to_strict_json_schema


class OpenAIProvider(OpenAICompatibleProvider):
    name = "openai"
    capabilities = LLMCapabilities(
        supports_structured_output=True,
        supports_json_mode=True,
        supports_tool_calling=True,
        supports_streaming=True,
    )

    def __init__(self, api_key: str, model: str):
        super().__init__(api_key=api_key, base_url="https://api.openai.com/v1", model=model)

    def _response_format(self, response_schema: dict) -> dict:
        return {
            "type": "json_schema",
            "json_schema": {
                "name": "open_planner_response",
                "schema": to_strict_json_schema(response_schema),
                "strict": True,
            },
        }
