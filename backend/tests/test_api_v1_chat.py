from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.api.routes_human_requests import HumanRequestAnswer, answer_request
from app.db.models import Conversation, Goal, HumanRequest, Memory, ToolCall


def test_chat_returns_message_blocks(client: TestClient):
    response = client.post("/api/chat", json={"message": "你好"})

    assert response.status_code == 200
    body = response.json()
    assert "conversation_id" in body
    assert isinstance(body["messages"], list)
    assert body["human_request"] is None
    assert isinstance(body["changed_resources"], list)


def test_pending_human_request_can_be_restored(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我周五前准备签证材料"})
    body = response.json()

    if body["human_request"] is None:
        raise AssertionError("Expected human request for goal decomposition")

    pending = client.get("/api/human-requests/pending")

    assert pending.status_code == 200
    assert pending.json()["id"] == body["human_request"]["id"]


def test_human_request_answer_rejects_duplicate(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我周五前准备签证材料"})
    request_id = response.json()["human_request"]["id"]

    first = client.post(
        f"/api/human-requests/{request_id}/answer",
        json={"response": {"confirmed": True}},
    )
    second = client.post(
        f"/api/human-requests/{request_id}/answer",
        json={"response": {"confirmed": True}},
    )

    assert first.status_code == 200
    assert first.json()["status"] == "answered"
    assert second.status_code == 409


def test_confirmed_goal_request_executes_once(session: Session):
    conversation = Conversation(channel="web")
    session.add(conversation)
    session.commit()
    request = HumanRequest(
        conversation_id=conversation.id,
        kind="confirm",
        prompt="Action requires confirmation",
        options=[],
    )
    session.add(request)
    session.commit()
    session.refresh(request)
    tool_call = ToolCall(
        conversation_id=conversation.id,
        human_request_id=request.id,
        tool_name="goal_tool",
        action_name="create_goal",
        risk_level="confirm_required",
        requires_confirmation=True,
        policy_decision="confirm",
        input={"title": "帮我周五前准备签证材料"},
        status="requires_confirmation",
    )
    session.add(tool_call)
    session.commit()

    first = answer_request(
        request.id,
        HumanRequestAnswer(response={"confirmed": True}),
        session,
    )

    goals = session.exec(select(Goal)).all()
    updated_tool_call = session.get(ToolCall, tool_call.id)
    assert first.status == "answered"
    assert len(goals) == 1
    assert goals[0].title == "帮我周五前准备签证材料"
    assert updated_tool_call is not None
    assert updated_tool_call.status == "success"

    with pytest.raises(HTTPException):
        answer_request(
            request.id,
            HumanRequestAnswer(response={"confirmed": True}),
            session,
        )
    assert len(session.exec(select(Goal)).all()) == 1


def test_confirmed_memory_request_executes_once(session: Session):
    conversation = Conversation(channel="web")
    session.add(conversation)
    session.commit()
    request = HumanRequest(
        conversation_id=conversation.id,
        kind="confirm",
        prompt="Saving memory requires confirmation",
        options=[],
    )
    session.add(request)
    session.commit()
    session.refresh(request)
    tool_call = ToolCall(
        conversation_id=conversation.id,
        human_request_id=request.id,
        tool_name="memory_tool",
        action_name="save_memory",
        risk_level="confirm_required",
        requires_confirmation=True,
        policy_decision="confirm",
        input={
            "key": "preference.important_tasks_time",
            "value": {"text": "我喜欢早上处理重要任务"},
            "category": "preference",
        },
        status="requires_confirmation",
    )
    session.add(tool_call)
    session.commit()

    first = answer_request(
        request.id,
        HumanRequestAnswer(response={"confirmed": True}),
        session,
    )

    memories = session.exec(select(Memory)).all()
    updated_tool_call = session.get(ToolCall, tool_call.id)
    assert first.status == "answered"
    assert len(memories) == 1
    assert memories[0].key == "preference.important_tasks_time"
    assert memories[0].value == {"text": "我喜欢早上处理重要任务"}
    assert updated_tool_call is not None
    assert updated_tool_call.status == "success"

    with pytest.raises(HTTPException):
        answer_request(
            request.id,
            HumanRequestAnswer(response={"confirmed": True}),
            session,
        )
    assert len(session.exec(select(Memory)).all()) == 1


def test_memory_chat_creates_confirm_request(client: TestClient):
    response = client.post("/api/chat", json={"message": "记住我喜欢早上处理重要任务"})

    assert response.status_code == 200
    body = response.json()
    assert body["human_request"]["kind"] == "confirm"


def test_file_edit_request_returns_unsupported_block(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我修改这个文件"})

    assert response.status_code == 200
    body = response.json()
    assert body["messages"][0]["type"] == "unsupported"
    assert "不支持" in body["messages"][0]["content"]["reason"]


def test_human_request_cancel_rejects_duplicate(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我周五前准备签证材料"})
    request_id = response.json()["human_request"]["id"]

    first = client.post(
        f"/api/human-requests/{request_id}/answer",
        json={"response": {"value": "cancel"}},
    )
    second = client.post(
        f"/api/human-requests/{request_id}/answer",
        json={"response": {"value": "cancel"}},
    )

    assert first.status_code == 200
    assert first.json()["status"] == "cancelled"
    assert second.status_code == 409


def test_human_request_answer_rejects_expired_cancel(session: Session):
    request = HumanRequest(
        conversation_id="c1",
        kind="confirm",
        prompt="确认？",
        options=[],
        updated_at=datetime.now(UTC) - timedelta(hours=25),
    )
    session.add(request)
    session.commit()
    session.refresh(request)

    with pytest.raises(HTTPException) as exc_info:
        answer_request(
            request.id,
            HumanRequestAnswer(response={"value": "cancel"}),
            session,
        )

    assert exc_info.value.status_code == 409
    expired = session.get(HumanRequest, request.id)
    assert expired is not None
    assert expired.status == "expired"
