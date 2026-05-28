from typing import Any, Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["read", "low_write", "confirm_required", "unsupported_or_external"]
ToolStatus = Literal["success", "failed", "requires_human", "rejected"]


class PlannedToolCall(BaseModel):
    tool_name: str
    action_name: str
    payload: dict[str, Any] = Field(default_factory=dict)
    risk_level: RiskLevel
    reason: str


class ToolResult(BaseModel):
    status: ToolStatus
    output: dict[str, Any] = Field(default_factory=dict)
    summary: str = ""
    error_message: str | None = None
    changed_resources: list[str] = Field(default_factory=list)
