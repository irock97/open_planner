from typing import Any

from app.agent.schemas import AgentState, AssistantMessageBlock, RequestUnderstanding
from app.llm.provider import LLMProvider
from app.llm.schemas import LLMMessage, LLMRequest
from app.llm.strict_schema import to_strict_json_schema
from app.search.provider import SearchProvider
from app.search.schemas import SearchRequest
from app.tools.schemas import PlannedToolCall


def understand_request(state: AgentState, llm: LLMProvider) -> dict[str, Any]:
    response = llm.generate(
        LLMRequest(
            purpose="understand_request",
            messages=[
                LLMMessage(
                    role="system",
                    content="Understand the user's request for a personal daily assistant.",
                ),
                LLMMessage(role="user", content=state.user_input),
            ],
            response_schema=to_strict_json_schema(RequestUnderstanding.model_json_schema()),
        )
    )
    understanding = RequestUnderstanding.model_validate(response.parsed or {})
    return {"understanding": understanding.model_dump()}


def gather_context(
    state: AgentState,
    search_provider: SearchProvider | None = None,
) -> dict[str, Any]:
    context = dict(state.context)
    understanding = state.understanding or {}

    if understanding.get("needs_search") and search_provider is not None:
        query = str(understanding.get("user_goal") or state.user_input)
        search_response = search_provider.search(SearchRequest(query=query))
        context["search"] = search_response.model_dump(mode="json")

    return {"context": context}


def plan_steps(state: AgentState, llm: LLMProvider) -> dict[str, Any]:
    response = llm.generate(
        LLMRequest(
            purpose="plan_steps",
            messages=[
                LLMMessage(
                    role="system",
                    content="Plan tool calls for the personal daily assistant. Return JSON only.",
                ),
                LLMMessage(role="user", content=_state_summary(state)),
            ],
            response_schema=_plan_steps_response_schema(),
        )
    )
    parsed = response.parsed or {}
    raw_calls = parsed if isinstance(parsed, list) else parsed.get("planned_tool_calls", [])
    planned_tool_calls = [
        _normalize_planned_tool_call(raw_call).model_dump() for raw_call in raw_calls
    ]
    return {"planned_tool_calls": planned_tool_calls}


def respond(state: AgentState, llm: LLMProvider | None = None) -> dict[str, Any]:
    if state.understanding and state.understanding.get("unsupported_reason"):
        block = AssistantMessageBlock(
            type="unsupported",
            content={"reason": state.understanding["unsupported_reason"]},
        )
        return {"message_blocks": [block.model_dump()]}

    if llm is not None:
        response = llm.generate(
            LLMRequest(
                purpose="respond",
                messages=[
                    LLMMessage(
                        role="system",
                        content="Write a concise response for the personal daily assistant.",
                    ),
                    LLMMessage(role="user", content=_state_summary(state)),
                ],
            )
        )
        text = response.text or (response.parsed or {}).get("text", "")
        return {"response": text, "message_blocks": [_text_block(text).model_dump()]}

    if state.message_blocks:
        return {"message_blocks": list(state.message_blocks)}

    if state.response:
        return {"message_blocks": [_text_block(state.response).model_dump()]}

    block = AssistantMessageBlock(
        type="action_summary",
        content={"planned_tool_calls": state.planned_tool_calls},
    )
    return {"message_blocks": [block.model_dump()]}


def _state_summary(state: AgentState) -> str:
    return state.model_dump_json()


def _text_block(text: str) -> AssistantMessageBlock:
    return AssistantMessageBlock(type="text", content={"text": text})


def _plan_steps_response_schema() -> dict[str, Any]:
    nullable_string = {"anyOf": [{"type": "string"}, {"type": "null"}]}
    payload_schema = {
        "type": "object",
        "properties": {
            "title": nullable_string,
            "message": nullable_string,
            "key": nullable_string,
            "value": {
                "anyOf": [
                    {"type": "string"},
                    {"type": "number"},
                    {"type": "boolean"},
                    {"type": "null"},
                ]
            },
            "category": nullable_string,
            "query": nullable_string,
            "task_id": nullable_string,
            "goal_id": nullable_string,
            "remind_at": nullable_string,
            "path": nullable_string,
        },
    }
    tool_call_schema = PlannedToolCall.model_json_schema()
    tool_call_schema["properties"]["payload"] = payload_schema
    return to_strict_json_schema(
        {
            "type": "object",
            "properties": {
                "planned_tool_calls": {
                    "type": "array",
                    "items": tool_call_schema,
                }
            },
        }
    )


def _normalize_planned_tool_call(raw_call: Any) -> PlannedToolCall:
    if isinstance(raw_call, dict) and isinstance(raw_call.get("payload"), dict):
        raw_call = {
            **raw_call,
            "payload": {
                key: value for key, value in raw_call["payload"].items() if value is not None
            },
        }
    return PlannedToolCall.model_validate(raw_call)
