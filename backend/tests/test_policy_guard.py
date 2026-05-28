from app.policy.guard import PolicyGuard
from app.tools.schemas import PlannedToolCall


def test_read_is_allowed():
    decision = PolicyGuard().evaluate(
        PlannedToolCall(
            tool_name="task_tool",
            action_name="list_tasks",
            payload={},
            risk_level="read",
            reason="user asked",
        )
    )

    assert decision.decision == "allow"


def test_memory_save_requires_confirmation():
    decision = PolicyGuard().evaluate(
        PlannedToolCall(
            tool_name="memory_tool",
            action_name="save_memory",
            payload={"key": "work_style", "value": {"preference": "morning"}},
            risk_level="low_write",
            reason="user asked to remember",
        )
    )

    assert decision.decision == "confirm"


def test_unsupported_file_tool_is_rejected():
    decision = PolicyGuard().evaluate(
        PlannedToolCall(
            tool_name="file_tool",
            action_name="edit_file",
            payload={"path": "a.txt"},
            risk_level="unsupported_or_external",
            reason="requires file access",
        )
    )

    assert decision.decision == "reject"
