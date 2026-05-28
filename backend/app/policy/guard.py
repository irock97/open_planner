from app.policy.schemas import PolicyDecision
from app.tools.schemas import PlannedToolCall

ACTION_RISK_LEVELS = {
    "task_tool": {
        "create_task": "low_write",
        "list_tasks": "read",
    },
    "goal_tool": {
        "list_goals": "read",
        "create_goal": "confirm_required",
    },
    "reminder_tool": {
        "create_reminder": "low_write",
    },
    "memory_tool": {
        "list_memories": "read",
        "save_memory": "confirm_required",
    },
    "search_tool": {
        "search": "read",
    },
    "human_tool": {
        "request_input": "confirm_required",
    },
}


class PolicyGuard:
    unsupported_tools = {"file_tool", "calendar_tool", "email_tool", "notes_tool"}

    def evaluate(self, call: PlannedToolCall) -> PolicyDecision:
        if call.tool_name in self.unsupported_tools:
            return PolicyDecision(
                decision="reject",
                reason="Tool is not supported in V1",
            )

        action_risk = ACTION_RISK_LEVELS.get(call.tool_name, {}).get(call.action_name)
        if action_risk is None:
            return PolicyDecision(decision="reject", reason="Tool action is not supported in V1")

        if action_risk == "read":
            return PolicyDecision(decision="allow", reason="Read-only action")

        if action_risk == "low_write":
            if self._has_required_payload(call):
                return PolicyDecision(decision="allow", reason="Low-risk single write")
            return PolicyDecision(decision="clarify", reason="Missing required fields")

        if action_risk == "confirm_required":
            if call.tool_name == "memory_tool" and call.action_name == "save_memory":
                return PolicyDecision(
                    decision="confirm",
                    reason="Saving memory requires confirmation",
                )
            return PolicyDecision(decision="confirm", reason="Action requires confirmation")

        return PolicyDecision(
            decision="reject",
            reason="Unsupported or external action",
        )

    def _has_required_payload(self, call: PlannedToolCall) -> bool:
        if call.action_name == "create_task":
            return _is_non_empty_string(call.payload.get("title"))
        if call.action_name == "create_reminder":
            return _is_non_empty_string(call.payload.get("message")) or _is_non_empty_string(
                call.payload.get("title")
            )
        return True


def _is_non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())
