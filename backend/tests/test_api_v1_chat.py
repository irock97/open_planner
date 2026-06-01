from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.api.routes_human_requests import HumanRequestAnswer, answer_request
from app.db.models import HumanRequest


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
