from sqlmodel import Session

from app.db.models import ToolCall
from app.memory.service import save_memory
from app.policy.guard import PolicyGuard
from app.policy.schemas import PolicyDecision
from app.tasks.service import create_goal_with_tasks, create_simple_task
from app.tools.schemas import PlannedToolCall, ToolResult

HUMAN_DECISIONS = {"clarify", "choose", "confirm"}
MAX_OUTPUT_SUMMARY_LENGTH = 2000


class ToolExecutor:
    def __init__(self, session: Session, policy_guard: PolicyGuard) -> None:
        self.session = session
        self.policy_guard = policy_guard

    def execute(self, conversation_id: str | None, call: PlannedToolCall) -> ToolResult:
        decision = self.policy_guard.evaluate(call)
        tool_call = self._record_tool_call(
            conversation_id=conversation_id,
            call=call,
            decision=decision,
        )

        if decision.decision == "allow":
            try:
                return self._execute_allowed(call=call, tool_call=tool_call)
            except Exception as exc:
                self.session.rollback()
                message = str(exc)
                self._mark_failed(tool_call=tool_call, message=message)
                return ToolResult(status="failed", error_message=message)

        if decision.decision in HUMAN_DECISIONS:
            return self._mark_requires_human(tool_call=tool_call, decision=decision)

        return self._mark_rejected(tool_call=tool_call, decision=decision)

    def _record_tool_call(
        self,
        conversation_id: str | None,
        call: PlannedToolCall,
        decision: PolicyDecision,
    ) -> ToolCall:
        tool_call = ToolCall(
            conversation_id=conversation_id,
            tool_name=call.tool_name,
            action_name=call.action_name,
            risk_level=call.risk_level,
            requires_confirmation=decision.decision in HUMAN_DECISIONS,
            policy_decision=decision.decision,
            input=call.payload,
        )
        self.session.add(tool_call)
        self.session.commit()
        self.session.refresh(tool_call)
        return tool_call

    def _execute_allowed(self, call: PlannedToolCall, tool_call: ToolCall) -> ToolResult:
        if call.tool_name == "task_tool" and call.action_name == "create_task":
            title = str(call.payload["title"]).strip()
            task = create_simple_task(
                session=self.session,
                title=title,
                due_at=None,
            )
            summary = f"Created task: {task.title}"
            self._mark_success(tool_call=tool_call, summary=summary)
            return ToolResult(
                status="success",
                output={"task_id": task.id, "title": task.title},
                summary=summary,
                changed_resources=["tasks"],
            )

        message = "Tool action is not implemented"
        self._mark_failed(tool_call=tool_call, message=message)
        return ToolResult(status="failed", error_message=message)

    def _mark_success(self, tool_call: ToolCall, summary: str) -> None:
        tool_call.status = "success"
        tool_call.output_summary = _truncate_summary(summary)
        self.session.add(tool_call)
        self.session.commit()

    def _mark_failed(self, tool_call: ToolCall, message: str) -> None:
        tool_call.status = "failed"
        tool_call.error_message = message
        self.session.add(tool_call)
        self.session.commit()

    def _mark_requires_human(
        self,
        tool_call: ToolCall,
        decision: PolicyDecision,
    ) -> ToolResult:
        tool_call.status = "requires_confirmation"
        tool_call.output_summary = _truncate_summary(decision.reason)
        self.session.add(tool_call)
        self.session.commit()
        return ToolResult(status="requires_human", summary=decision.reason)

    def _mark_rejected(self, tool_call: ToolCall, decision: PolicyDecision) -> ToolResult:
        tool_call.status = "rejected"
        tool_call.error_message = decision.reason
        self.session.add(tool_call)
        self.session.commit()
        return ToolResult(status="rejected", error_message=decision.reason)

    def execute_confirmed_tool_call(self, tool_call: ToolCall) -> ToolResult:
        try:
            result = self._execute_confirmed(tool_call)
        except Exception as exc:
            self.session.rollback()
            message = str(exc)
            self._mark_failed(tool_call=tool_call, message=message)
            return ToolResult(status="failed", error_message=message)
        self._mark_success(tool_call=tool_call, summary=result.summary)
        return result

    def _execute_confirmed(self, tool_call: ToolCall) -> ToolResult:
        if tool_call.tool_name == "goal_tool" and tool_call.action_name == "create_goal":
            title = str(tool_call.input["title"]).strip()
            raw_tasks = tool_call.input.get("tasks", [])
            task_titles = [str(task).strip() for task in raw_tasks if str(task).strip()]
            goal = create_goal_with_tasks(
                session=self.session,
                title=title,
                task_titles=task_titles,
            )
            changed_resources = ["goals"]
            if task_titles:
                changed_resources.append("tasks")
            return ToolResult(
                status="success",
                output={"goal_id": goal.id, "title": goal.title},
                summary=f"Created goal: {goal.title}",
                changed_resources=changed_resources,
            )

        if tool_call.tool_name == "memory_tool" and tool_call.action_name == "save_memory":
            key = str(tool_call.input["key"]).strip()
            category = str(tool_call.input.get("category") or "preference").strip()
            value = tool_call.input.get("value", {})
            if not isinstance(value, dict):
                value = {"text": str(value)}
            memory = save_memory(
                session=self.session,
                key=key,
                value=value,
                category=category,
            )
            return ToolResult(
                status="success",
                output={"memory_id": memory.id, "key": memory.key},
                summary=f"Saved memory: {memory.key}",
                changed_resources=["memories"],
            )

        raise ValueError("Confirmed tool action is not implemented")


def _truncate_summary(summary: str) -> str:
    return summary[:MAX_OUTPUT_SUMMARY_LENGTH]
