from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.db.session import get_session
from app.main import create_app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def override_session() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client


def test_chat_creates_simple_task(client: TestClient):
    response = client.post("/api/chat", json={"message": "提醒我给房东发消息"})
    assert response.status_code == 200
    body = response.json()
    assert body["pending_confirmation"] is False
    assert body["response"] == "已创建任务：提醒我给房东发消息"

    tasks = client.get("/api/tasks/today").json()
    assert tasks == []


def test_chat_returns_confirmation_for_goal(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我周五前搞定签证材料"})
    assert response.status_code == 200
    body = response.json()
    assert body["pending_confirmation"] is True
    assert body["draft_plan"]["goal_title"] == "帮我周五前搞定签证材料"
