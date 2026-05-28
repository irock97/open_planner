from app.policy.schemas import PolicyDecision
from app.tools.schemas import PlannedToolCall


class PolicyGuard:
    unsupported_tools = {"file_tool", "calendar_tool", "email_tool", "notes_tool"}

    def evaluate(self, call: PlannedToolCall) -> PolicyDecision:
        if call.tool_name in self.unsupported_tools:
            return PolicyDecision(
                decision="reject",
                reason="Tool is not supported in V1",
            )

        if call.tool_name == "memory_tool" and call.action_name == "save_memory":
            return PolicyDecision(
                decision="confirm",
                reason="Saving memory requires confirmation",
            )

        if call.risk_level == "read":
            return PolicyDecision(decision="allow", reason="Read-only action")

        if call.risk_level == "low_write":
            if self._has_required_payload(call):
                return PolicyDecision(decision="allow", reason="Low-risk single write")
            return PolicyDecision(decision="clarify", reason="Missing required fields")

        if call.risk_level == "confirm_required":
            return PolicyDecision(decision="confirm", reason="Action requires confirmation")

        return PolicyDecision(
            decision="reject",
            reason="Unsupported or external action",
        )

    def _has_required_payload(self, call: PlannedToolCall) -> bool:
        if call.action_name == "create_task":
            return bool(call.payload.get("title"))
        if call.action_name == "create_reminder":
            return bool(call.payload.get("message") or call.payload.get("title"))
        return True
