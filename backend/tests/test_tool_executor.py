from sqlmodel import Session, select

from app.db.models import Task, ToolCall
from app.policy.guard import PolicyGuard
from app.tools.executor import ToolExecutor
from app.tools.schemas import PlannedToolCall


def test_executor_creates_low_risk_task(session: Session):
    executor = ToolExecutor(session=session, policy_guard=PolicyGuard())

    result = executor.execute(
        conversation_id="c1",
        call=PlannedToolCall(
            tool_name="task_tool",
            action_name="create_task",
            payload={"title": "交房租"},
            risk_level="low_write",
            reason="single task",
        ),
    )

    tasks = session.exec(select(Task)).all()
    tool_calls = session.exec(select(ToolCall)).all()

    assert result.status == "success"
    assert tasks[0].title == "交房租"
    assert tool_calls[0].policy_decision == "allow"


def test_executor_persists_rejected_policy_status(session: Session):
    executor = ToolExecutor(session=session, policy_guard=PolicyGuard())

    result = executor.execute(
        conversation_id="c1",
        call=PlannedToolCall(
            tool_name="file_tool",
            action_name="edit_file",
            payload={"path": "a.txt"},
            risk_level="unsupported_or_external",
            reason="requires file access",
        ),
    )

    tool_calls = session.exec(select(ToolCall)).all()

    assert result.status == "rejected"
    assert tool_calls[0].policy_decision == "reject"
    assert tool_calls[0].status == "rejected"


def test_executor_requires_human_for_confirmation(session: Session):
    executor = ToolExecutor(session=session, policy_guard=PolicyGuard())

    result = executor.execute(
        conversation_id="c1",
        call=PlannedToolCall(
            tool_name="memory_tool",
            action_name="save_memory",
            payload={"key": "work_style", "value": {"preference": "morning"}},
            risk_level="low_write",
            reason="remember preference",
        ),
    )

    tool_calls = session.exec(select(ToolCall)).all()

    assert result.status == "requires_human"
    assert tool_calls[0].requires_confirmation is True
    assert tool_calls[0].status == "requires_confirmation"


def test_executor_marks_unimplemented_allowed_action_failed(session: Session):
    executor = ToolExecutor(session=session, policy_guard=PolicyGuard())

    result = executor.execute(
        conversation_id="c1",
        call=PlannedToolCall(
            tool_name="task_tool",
            action_name="list_tasks",
            payload={},
            risk_level="read",
            reason="show tasks",
        ),
    )

    tool_calls = session.exec(select(ToolCall)).all()

    assert result.status == "failed"
    assert tool_calls[0].policy_decision == "allow"
    assert tool_calls[0].status == "failed"


def test_executor_marks_existing_tool_call_failed_on_execution_error(
    session: Session,
    monkeypatch,
):
    def fail_create_simple_task(*args, **kwargs):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr("app.tools.executor.create_simple_task", fail_create_simple_task)
    executor = ToolExecutor(session=session, policy_guard=PolicyGuard())

    result = executor.execute(
        conversation_id="c1",
        call=PlannedToolCall(
            tool_name="task_tool",
            action_name="create_task",
            payload={"title": "交房租"},
            risk_level="low_write",
            reason="single task",
        ),
    )

    tool_calls = session.exec(select(ToolCall)).all()

    assert result.status == "failed"
    assert result.error_message == "database unavailable"
    assert tool_calls[0].status == "failed"
    assert tool_calls[0].error_message == "database unavailable"
