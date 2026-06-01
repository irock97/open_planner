from fastapi.testclient import TestClient


def test_chat_creates_simple_task(client: TestClient):
    response = client.post("/api/chat", json={"message": "提醒我给房东发消息"})
    assert response.status_code == 200
    body = response.json()
    assert body["human_request"] is None
    assert body["changed_resources"] == ["tasks"]
    assert body["messages"][0]["type"] == "text"
    assert body["messages"][0]["content"]["text"] == "Created task: 提醒我给房东发消息"

    tasks = client.get("/api/tasks/today").json()
    assert tasks == []


def test_chat_returns_confirmation_for_goal(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我周五前搞定签证材料"})
    assert response.status_code == 200
    body = response.json()
    assert body["human_request"]["kind"] == "confirm"
    assert body["messages"][0]["type"] == "human_request"
