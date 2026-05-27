from datetime import UTC, datetime

from app.db.models import Goal, HumanRequest, Memory, Reminder, Task, ToolCall


def test_goal_defaults_to_active():
    goal = Goal(title="Prepare visa materials")
    assert goal.status == "active"
    assert goal.title == "Prepare visa materials"


def test_task_defaults_to_todo_and_chat_source():
    task = Task(title="Collect passport scan")
    assert task.status == "todo"
    assert task.source == "chat"


def test_reminder_defaults_to_pending():
    reminder = Reminder(message="Check documents", remind_at=datetime.now(UTC))
    assert reminder.status == "pending"
    assert reminder.channel == "web"


def test_memory_accepts_structured_value():
    memory = Memory(
        key="summary_style",
        value={"mode": "short_actionable"},
        category="preference",
    )
    assert memory.value["mode"] == "short_actionable"
    assert memory.confidence == 1.0


def test_tool_call_defaults_to_pending():
    tool_call = ToolCall(tool_name="draft_generation", input={"topic": "visa checklist"})
    assert tool_call.status == "pending"


def test_human_request_defaults():
    request = HumanRequest(
        conversation_id="c1",
        kind="confirm",
        prompt="确认创建任务？",
        options=[{"label": "确认", "value": "confirm"}],
    )

    assert request.status == "pending"
    assert request.response is None
    assert request.options[0]["value"] == "confirm"


def test_tool_call_v1_audit_fields():
    call = ToolCall(
        conversation_id="c1",
        tool_name="task_tool",
        action_name="create_task",
        risk_level="low_write",
        requires_confirmation=False,
        policy_decision="allow",
        input={"title": "交房租"},
    )

    assert call.status == "pending"
    assert call.policy_decision == "allow"
