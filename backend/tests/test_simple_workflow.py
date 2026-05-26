from sqlmodel import Session, select

from app.agent.schemas import AgentState, UserEvent
from app.agent.simple_workflow import SimpleAgentWorkflow
from app.db.models import Task


def test_simple_task_creation(session: Session):
    workflow = SimpleAgentWorkflow(session)
    state = AgentState(conversation_id="c1", user_input="提醒我给房东发消息")
    result = workflow.run(state)

    tasks = session.exec(select(Task)).all()
    assert result.intent == "create_task"
    assert result.pending_confirmation is False
    assert result.response == "已创建任务：提醒我给房东发消息"
    assert tasks[0].title == "提醒我给房东发消息"


def test_goal_like_request_requires_confirmation(session: Session):
    workflow = SimpleAgentWorkflow(session)
    state = AgentState(conversation_id="c1", user_input="帮我周五前搞定签证材料")
    result = workflow.run(state)

    assert result.intent == "create_goal"
    assert result.pending_confirmation is True
    assert "是否创建这些任务" in result.response
    assert result.draft_plan is not None
    assert len(result.draft_plan["tasks"]) == 5


def test_confirmed_goal_plan_creates_tasks(session: Session):
    workflow = SimpleAgentWorkflow(session)
    state = AgentState(conversation_id="c1", user_input="帮我周五前搞定签证材料")
    draft = workflow.run(state)
    confirmed = workflow.resume(draft, UserEvent(type="confirm", text="确认"))

    assert confirmed.pending_confirmation is False
    assert "已创建目标" in confirmed.response
    tasks = session.exec(select(Task)).all()
    assert len(tasks) == 5
