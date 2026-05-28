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
