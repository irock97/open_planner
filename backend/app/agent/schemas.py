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


class UserEvent(BaseModel):
    type: Literal["confirm", "revise", "cancel", "message"]
    text: str
