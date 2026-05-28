from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentState(BaseModel):
    conversation_id: str
    user_input: str
    intent: str | None = None
    extracted: dict[str, Any] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)
    draft_plan: dict[str, Any] | None = None
    pending_confirmation: bool = False
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    response: str = ""
    understanding: dict[str, Any] | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    planned_tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    message_blocks: list[dict[str, Any]] = Field(default_factory=list)
    human_request_id: str | None = None
    changed_resources: list[str] = Field(default_factory=list)


class UserEvent(BaseModel):
    type: Literal["confirm", "revise", "cancel", "message"]
    text: str


class AssistantMessageBlock(BaseModel):
    type: Literal[
        "text",
        "search_results",
        "action_summary",
        "human_request",
        "unsupported",
        "error",
    ]
    content: dict[str, Any]


class RequestUnderstanding(BaseModel):
    user_goal: str
    request_kind: str
    required_capabilities: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    needs_search: bool = False
    needs_internal_action: bool = False
    confidence: float = 1.0
    unsupported_reason: str | None = None
