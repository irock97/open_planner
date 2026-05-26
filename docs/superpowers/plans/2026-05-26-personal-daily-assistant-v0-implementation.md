# Personal Daily Assistant V0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the V0 foundation for a single-user personal daily assistant with a FastAPI backend, SQLModel persistence, a LangGraph-compatible workflow boundary, reminders, and a Next.js dashboard with in-dashboard chat.

**Architecture:** Use a small monorepo with `backend/` and `frontend/`. FastAPI owns all business logic, database writes, agent workflow, reminders, and tool records. Next.js owns pages, UI, client state, and calls FastAPI only; do not add Next.js API routes.

**Tech Stack:** Python 3.12, FastAPI, SQLModel, Pydantic, APScheduler, pytest, Next.js, React, TypeScript, Tailwind, shadcn/ui-style component primitives.

---

## Scope

This plan implements V0 from the spec:

- Backend project scaffold.
- SQLModel models for goals, tasks, reminders, conversations, messages, memories, and tool calls.
- Database session management with SQLite for local development.
- Chat-like API endpoint with a simple workflow implementation.
- In-dashboard chat UI.
- Basic task dashboard.
- Simple reminder scheduler service.
- Unit tests and integration tests for backend behavior.

This plan deliberately does not implement V1 goal decomposition with LLM planning, V2 web search tools, external chat adapters, LangGraph migration, or real external execution. It creates interfaces that those later plans can extend.

## File Structure

Create this structure:

```text
backend/
  pyproject.toml
  README.md
  app/
    __init__.py
    main.py
    config.py
    api/
      __init__.py
      routes_chat.py
      routes_tasks.py
      routes_activity.py
      routes_memory.py
    agent/
      __init__.py
      schemas.py
      workflow.py
      simple_workflow.py
    db/
      __init__.py
      models.py
      session.py
      init_db.py
    scheduler/
      __init__.py
      service.py
    tasks/
      __init__.py
      service.py
    memory/
      __init__.py
      service.py
    tools/
      __init__.py
      schemas.py
  tests/
    conftest.py
    test_models.py
    test_task_service.py
    test_simple_workflow.py
    test_api_chat.py
    test_scheduler_service.py
frontend/
  package.json
  next.config.mjs
  tsconfig.json
  tailwind.config.ts
  postcss.config.mjs
  app/
    globals.css
    layout.tsx
    page.tsx
    tasks/
      page.tsx
    memory/
      page.tsx
    activity/
      page.tsx
  components/
    AppShell.tsx
    ChatPanel.tsx
    TaskList.tsx
    StatusBadge.tsx
  lib/
    api.ts
    types.ts
docker-compose.yml
.env.example
```

Responsibility boundaries:

- `backend/app/api/*`: request/response wiring only.
- `backend/app/agent/*`: workflow state, protocol, and simple V0 workflow.
- `backend/app/tasks/service.py`: task, goal, and reminder writes and reads.
- `backend/app/db/models.py`: SQLModel source of truth for persistent tables.
- `backend/app/scheduler/service.py`: due reminder selection and status transitions.
- `frontend/lib/api.ts`: all FastAPI calls.
- `frontend/components/*`: presentational and small interactive components.
- `frontend/app/*`: route-level composition.

## Task 1: Backend Project Scaffold

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/README.md`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/main.py`
- Create: `backend/app/api/__init__.py`
- Create: `.env.example`

- [ ] **Step 1: Create backend package metadata**

Create `backend/pyproject.toml`:

```toml
[project]
name = "personal-daily-assistant-backend"
version = "0.1.0"
description = "FastAPI backend for a personal daily assistant agent"
requires-python = ">=3.12"
dependencies = [
  "apscheduler>=3.10.4",
  "fastapi>=0.115.0",
  "httpx>=0.27.0",
  "pydantic-settings>=2.6.0",
  "sqlmodel>=0.0.22",
  "uvicorn[standard]>=0.30.0"
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3.0",
  "pytest-asyncio>=0.24.0",
  "ruff>=0.8.0"
]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

- [ ] **Step 2: Add backend configuration**

Create `backend/app/config.py`:

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Daily Assistant"
    database_url: str = "sqlite:///./assistant.db"
    cors_origins: str = "http://localhost:3000"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="ASSISTANT_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 3: Add FastAPI app shell**

Create `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 4: Add package marker files and environment example**

Create empty files:

```text
backend/app/__init__.py
backend/app/api/__init__.py
```

Create `.env.example`:

```env
ASSISTANT_DATABASE_URL=sqlite:///./assistant.db
ASSISTANT_CORS_ORIGINS=http://localhost:3000
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

- [ ] **Step 5: Add backend README**

Create `backend/README.md`:

```markdown
# Personal Daily Assistant Backend

FastAPI backend for the personal daily assistant MVP.

## Local development

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Health check:

```bash
curl http://localhost:8000/health
```
```

- [ ] **Step 6: Verify backend health endpoint**

Run:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --port 8000
```

In another terminal:

```bash
curl http://localhost:8000/health
```

Expected:

```json
{"status":"ok"}
```

- [ ] **Step 7: Commit**

```bash
git add .env.example backend
git commit -m "chore: scaffold FastAPI backend"
```

## Task 2: Database Models and Session Management

**Files:**
- Create: `backend/app/db/__init__.py`
- Create: `backend/app/db/models.py`
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/init_db.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_models.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Write model tests**

Create `backend/tests/test_models.py`:

```python
from datetime import UTC, datetime

from app.db.models import Goal, Memory, Reminder, Task, ToolCall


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
cd backend
pytest tests/test_models.py -v
```

Expected: FAIL because `app.db.models` does not exist.

- [ ] **Step 3: Implement SQLModel models**

Create `backend/app/db/models.py`:

```python
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, Relationship, SQLModel


def new_id() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(UTC)


class Goal(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    title: str
    description: str | None = None
    status: str = "active"
    priority: int = 3
    deadline: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    tasks: list["Task"] = Relationship(back_populates="goal")
    reminders: list["Reminder"] = Relationship(back_populates="goal")


class Task(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    goal_id: str | None = Field(default=None, foreign_key="goal.id")
    title: str
    description: str | None = None
    status: str = "todo"
    priority: int = 3
    due_at: datetime | None = None
    estimated_minutes: int | None = None
    source: str = "chat"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    goal: Goal | None = Relationship(back_populates="tasks")
    reminders: list["Reminder"] = Relationship(back_populates="task")


class Reminder(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    task_id: str | None = Field(default=None, foreign_key="task.id")
    goal_id: str | None = Field(default=None, foreign_key="goal.id")
    message: str
    remind_at: datetime
    channel: str = "web"
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)

    task: Task | None = Relationship(back_populates="reminders")
    goal: Goal | None = Relationship(back_populates="reminders")


class Memory(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    key: str = Field(index=True)
    value: dict[str, Any] = Field(sa_column=Column(JSON))
    category: str
    confidence: float = 1.0
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Conversation(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    channel: str = "web"
    external_thread_id: str | None = None
    status: str = "open"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    messages: list["Message"] = Relationship(back_populates="conversation")
    tool_calls: list["ToolCall"] = Relationship(back_populates="conversation")


class Message(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str = Field(foreign_key="conversation.id")
    role: str
    content: str
    created_at: datetime = Field(default_factory=utc_now)

    conversation: Conversation = Relationship(back_populates="messages")


class ToolCall(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str | None = Field(default=None, foreign_key="conversation.id")
    tool_name: str
    input: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    output_summary: str | None = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)

    conversation: Conversation | None = Relationship(back_populates="tool_calls")
```

- [ ] **Step 4: Add database session helpers**

Create `backend/app/db/session.py`:

```python
from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

engine = create_engine(
    get_settings().database_url,
    connect_args={"check_same_thread": False}
    if get_settings().database_url.startswith("sqlite")
    else {},
)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

Create `backend/app/db/init_db.py`:

```python
from app.db.session import create_db_and_tables


def main() -> None:
    create_db_and_tables()


if __name__ == "__main__":
    main()
```

Create empty file:

```text
backend/app/db/__init__.py
```

- [ ] **Step 5: Wire startup table creation**

Modify `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.session import create_db_and_tables


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup() -> None:
        create_db_and_tables()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 6: Run model tests**

Run:

```bash
cd backend
pytest tests/test_models.py -v
```

Expected: PASS for all tests in `test_models.py`.

- [ ] **Step 7: Commit**

```bash
git add backend/app/db backend/app/main.py backend/tests
git commit -m "feat: add persistence models"
```

## Task 3: Task and Reminder Service

**Files:**
- Create: `backend/app/tasks/__init__.py`
- Create: `backend/app/tasks/service.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_task_service.py`

- [ ] **Step 1: Add test session fixture**

Create `backend/tests/conftest.py`:

```python
from collections.abc import Generator

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture()
def session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
```

- [ ] **Step 2: Write service tests**

Create `backend/tests/test_task_service.py`:

```python
from datetime import UTC, datetime, timedelta

from sqlmodel import Session

from app.db.models import Reminder
from app.tasks.service import (
    create_goal_with_tasks,
    create_simple_task,
    list_active_goals,
    list_today_tasks,
    mark_task_done,
)


def test_create_simple_task(session: Session):
    task = create_simple_task(session, title="Email landlord", due_at=None)
    assert task.id
    assert task.title == "Email landlord"
    assert task.status == "todo"


def test_create_goal_with_tasks(session: Session):
    goal = create_goal_with_tasks(
        session,
        title="Prepare visa materials",
        task_titles=["Confirm visa type", "Collect passport scan"],
    )
    assert goal.title == "Prepare visa materials"
    assert len(goal.tasks) == 2
    assert goal.tasks[0].title == "Confirm visa type"


def test_list_today_tasks(session: Session):
    now = datetime.now(UTC)
    create_simple_task(session, title="Due today", due_at=now + timedelta(hours=2))
    create_simple_task(session, title="Due tomorrow", due_at=now + timedelta(days=1))
    tasks = list_today_tasks(session, now=now)
    assert [task.title for task in tasks] == ["Due today"]


def test_mark_task_done(session: Session):
    task = create_simple_task(session, title="Finish report", due_at=None)
    updated = mark_task_done(session, task.id)
    assert updated.status == "done"


def test_list_active_goals(session: Session):
    create_goal_with_tasks(session, title="Move apartment", task_titles=["Book movers"])
    goals = list_active_goals(session)
    assert [goal.title for goal in goals] == ["Move apartment"]


def test_due_reminder_can_be_created_with_task(session: Session):
    now = datetime.now(UTC)
    task = create_simple_task(session, title="Call bank", due_at=now)
    reminder = Reminder(task_id=task.id, message="Call bank", remind_at=now)
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    assert reminder.status == "pending"
```

- [ ] **Step 3: Run tests to verify they fail**

Run:

```bash
cd backend
pytest tests/test_task_service.py -v
```

Expected: FAIL because `app.tasks.service` does not exist.

- [ ] **Step 4: Implement task service**

Create `backend/app/tasks/service.py`:

```python
from datetime import UTC, datetime, time

from sqlmodel import Session, col, select

from app.db.models import Goal, Task, utc_now


def create_simple_task(session: Session, title: str, due_at: datetime | None) -> Task:
    task = Task(title=title, due_at=due_at)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


def create_goal_with_tasks(session: Session, title: str, task_titles: list[str]) -> Goal:
    goal = Goal(title=title)
    session.add(goal)
    session.commit()
    session.refresh(goal)

    for task_title in task_titles:
        session.add(Task(goal_id=goal.id, title=task_title))

    session.commit()
    session.refresh(goal)
    return goal


def list_today_tasks(session: Session, now: datetime | None = None) -> list[Task]:
    current = now or utc_now()
    start = datetime.combine(current.date(), time.min, tzinfo=UTC)
    end = datetime.combine(current.date(), time.max, tzinfo=UTC)
    statement = (
        select(Task)
        .where(Task.due_at >= start)
        .where(Task.due_at <= end)
        .where(col(Task.status).in_(["todo", "doing", "blocked"]))
        .order_by(Task.due_at)
    )
    return list(session.exec(statement).all())


def list_active_goals(session: Session) -> list[Goal]:
    statement = select(Goal).where(Goal.status == "active").order_by(Goal.created_at)
    return list(session.exec(statement).all())


def mark_task_done(session: Session, task_id: str) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise ValueError(f"Task not found: {task_id}")
    task.status = "done"
    task.updated_at = utc_now()
    session.add(task)
    session.commit()
    session.refresh(task)
    return task
```

Create empty file:

```text
backend/app/tasks/__init__.py
```

- [ ] **Step 5: Run service tests**

Run:

```bash
cd backend
pytest tests/test_task_service.py -v
```

Expected: PASS for all tests in `test_task_service.py`.

- [ ] **Step 6: Commit**

```bash
git add backend/app/tasks backend/tests/conftest.py backend/tests/test_task_service.py
git commit -m "feat: add task service"
```

## Task 4: LangGraph-Compatible Simple Workflow

**Files:**
- Create: `backend/app/agent/__init__.py`
- Create: `backend/app/agent/schemas.py`
- Create: `backend/app/agent/workflow.py`
- Create: `backend/app/agent/simple_workflow.py`
- Create: `backend/tests/test_simple_workflow.py`

- [ ] **Step 1: Write workflow tests**

Create `backend/tests/test_simple_workflow.py`:

```python
from sqlmodel import Session

from app.agent.schemas import AgentState, UserEvent
from app.agent.simple_workflow import SimpleAgentWorkflow
from app.db.models import Task


def test_simple_task_creation(session: Session):
    workflow = SimpleAgentWorkflow(session)
    state = AgentState(conversation_id="c1", user_input="提醒我给房东发消息")
    result = workflow.run(state)

    tasks = session.query(Task).all()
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
    tasks = session.query(Task).all()
    assert len(tasks) == 5
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
cd backend
pytest tests/test_simple_workflow.py -v
```

Expected: FAIL because `app.agent.schemas` does not exist.

- [ ] **Step 3: Add workflow schemas**

Create `backend/app/agent/schemas.py`:

```python
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentState(BaseModel):
    conversation_id: str
    user_input: str
    intent: str | None = None
    extracted: dict[str, Any] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)
    draft_plan: dict[str, Any] | None = None
    pending_confirmation: bool = False
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    response: str = ""


class UserEvent(BaseModel):
    type: Literal["confirm", "revise", "cancel", "message"]
    text: str
```

- [ ] **Step 4: Add workflow protocol**

Create `backend/app/agent/workflow.py`:

```python
from typing import Protocol

from app.agent.schemas import AgentState, UserEvent


class AgentWorkflow(Protocol):
    def run(self, state: AgentState) -> AgentState:
        raise NotImplementedError

    def resume(self, state: AgentState, event: UserEvent) -> AgentState:
        raise NotImplementedError
```

- [ ] **Step 5: Add simple workflow implementation**

Create `backend/app/agent/simple_workflow.py`:

```python
from sqlmodel import Session

from app.agent.schemas import AgentState, UserEvent
from app.tasks.service import create_goal_with_tasks, create_simple_task


VISA_TASKS = [
    "确认签证类型和材料清单",
    "整理护照、照片、身份证明",
    "准备在职、在读或财务证明",
    "填写申请表",
    "检查并补齐材料",
]


class SimpleAgentWorkflow:
    def __init__(self, session: Session):
        self.session = session

    def run(self, state: AgentState) -> AgentState:
        state.intent = self._classify_intent(state.user_input)
        if state.intent == "create_goal":
            return self._draft_goal_plan(state)
        task = create_simple_task(self.session, title=state.user_input, due_at=None)
        state.pending_confirmation = False
        state.response = f"已创建任务：{task.title}"
        return state

    def resume(self, state: AgentState, event: UserEvent) -> AgentState:
        if event.type == "confirm" and state.draft_plan is not None:
            goal = create_goal_with_tasks(
                self.session,
                title=state.draft_plan["goal_title"],
                task_titles=state.draft_plan["tasks"],
            )
            state.pending_confirmation = False
            state.response = f"已创建目标：{goal.title}"
            return state
        if event.type == "cancel":
            state.pending_confirmation = False
            state.response = "已取消创建。"
            return state
        state.response = "请确认、修改或取消这个计划。"
        return state

    def _classify_intent(self, text: str) -> str:
        if "搞定" in text or "准备" in text:
            return "create_goal"
        return "create_task"

    def _draft_goal_plan(self, state: AgentState) -> AgentState:
        state.draft_plan = {
            "goal_title": state.user_input,
            "tasks": VISA_TASKS,
        }
        state.pending_confirmation = True
        task_lines = "\n".join(f"{index}. {task}" for index, task in enumerate(VISA_TASKS, 1))
        state.response = f"建议拆成这些任务：\n{task_lines}\n是否创建这些任务？"
        return state
```

Create empty file:

```text
backend/app/agent/__init__.py
```

- [ ] **Step 6: Run workflow tests**

Run:

```bash
cd backend
pytest tests/test_simple_workflow.py -v
```

Expected: PASS for all tests in `test_simple_workflow.py`.

- [ ] **Step 7: Commit**

```bash
git add backend/app/agent backend/tests/test_simple_workflow.py
git commit -m "feat: add simple agent workflow"
```

## Task 5: Chat and Task APIs

**Files:**
- Create: `backend/app/api/routes_chat.py`
- Create: `backend/app/api/routes_tasks.py`
- Create: `backend/app/api/routes_activity.py`
- Create: `backend/app/api/routes_memory.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_api_chat.py`

- [ ] **Step 1: Write API tests**

Create `backend/tests/test_api_chat.py`:

```python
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
```

- [ ] **Step 2: Run API tests to verify they fail**

Run:

```bash
cd backend
pytest tests/test_api_chat.py -v
```

Expected: FAIL because `/api/chat` is not registered.

- [ ] **Step 3: Add chat API routes**

Create `backend/app/api/routes_chat.py`:

```python
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from app.agent.schemas import AgentState
from app.agent.simple_workflow import SimpleAgentWorkflow
from app.db.models import Conversation, Message
from app.db.session import get_session

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    pending_confirmation: bool
    draft_plan: dict[str, Any] | None


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, session: Session = Depends(get_session)) -> ChatResponse:
    conversation = _get_or_create_conversation(session, request.conversation_id)
    session.add(Message(conversation_id=conversation.id, role="user", content=request.message))
    session.commit()

    workflow = SimpleAgentWorkflow(session)
    result = workflow.run(
        AgentState(conversation_id=conversation.id, user_input=request.message)
    )

    session.add(Message(conversation_id=conversation.id, role="assistant", content=result.response))
    session.commit()

    return ChatResponse(
        conversation_id=conversation.id,
        response=result.response,
        pending_confirmation=result.pending_confirmation,
        draft_plan=result.draft_plan,
    )


def _get_or_create_conversation(session: Session, conversation_id: str | None) -> Conversation:
    if conversation_id is not None:
        existing = session.get(Conversation, conversation_id)
        if existing is not None:
            return existing
    conversation = Conversation(channel="web")
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation
```

- [ ] **Step 4: Add task API routes**

Create `backend/app/api/routes_tasks.py`:

```python
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from app.db.session import get_session
from app.tasks.service import list_active_goals, list_today_tasks, mark_task_done

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class TaskResponse(BaseModel):
    id: str
    title: str
    status: str
    due_at: datetime | None


class GoalResponse(BaseModel):
    id: str
    title: str
    status: str


@router.get("/today", response_model=list[TaskResponse])
def today_tasks(session: Session = Depends(get_session)) -> list[TaskResponse]:
    return [
        TaskResponse(id=task.id, title=task.title, status=task.status, due_at=task.due_at)
        for task in list_today_tasks(session)
    ]


@router.get("/goals", response_model=list[GoalResponse])
def active_goals(session: Session = Depends(get_session)) -> list[GoalResponse]:
    return [
        GoalResponse(id=goal.id, title=goal.title, status=goal.status)
        for goal in list_active_goals(session)
    ]


@router.post("/{task_id}/done", response_model=TaskResponse)
def complete_task(task_id: str, session: Session = Depends(get_session)) -> TaskResponse:
    task = mark_task_done(session, task_id)
    return TaskResponse(id=task.id, title=task.title, status=task.status, due_at=task.due_at)
```

- [ ] **Step 5: Add activity and memory routes**

Create `backend/app/api/routes_activity.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/api/activity", tags=["activity"])


@router.get("")
def list_activity() -> list[dict[str, str]]:
    return []
```

Create `backend/app/api/routes_memory.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/api/memory", tags=["memory"])


@router.get("")
def list_memory() -> list[dict[str, str]]:
    return []
```

- [ ] **Step 6: Register routers**

Modify `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_activity import router as activity_router
from app.api.routes_chat import router as chat_router
from app.api.routes_memory import router as memory_router
from app.api.routes_tasks import router as tasks_router
from app.config import get_settings
from app.db.session import create_db_and_tables


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup() -> None:
        create_db_and_tables()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(chat_router)
    app.include_router(tasks_router)
    app.include_router(memory_router)
    app.include_router(activity_router)
    return app


app = create_app()
```

- [ ] **Step 7: Run API tests**

Run:

```bash
cd backend
pytest tests/test_api_chat.py -v
```

Expected: PASS for all tests in `test_api_chat.py`.

- [ ] **Step 8: Run all backend tests**

Run:

```bash
cd backend
pytest -v
```

Expected: PASS for all backend tests.

- [ ] **Step 9: Commit**

```bash
git add backend/app/api backend/app/main.py backend/tests/test_api_chat.py
git commit -m "feat: add chat and task APIs"
```

## Task 6: Reminder Scheduler Service

**Files:**
- Create: `backend/app/scheduler/__init__.py`
- Create: `backend/app/scheduler/service.py`
- Modify: `backend/app/config.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_scheduler_service.py`

- [ ] **Step 1: Write scheduler tests**

Create `backend/tests/test_scheduler_service.py`:

```python
from datetime import UTC, datetime, timedelta

from sqlmodel import Session

from app.db.models import Reminder
from app.scheduler.service import collect_due_reminders, create_scheduler


def test_collect_due_reminders_marks_due_items_sent(session: Session):
    now = datetime.now(UTC)
    due = Reminder(message="Due reminder", remind_at=now - timedelta(minutes=1))
    future = Reminder(message="Future reminder", remind_at=now + timedelta(minutes=10))
    session.add(due)
    session.add(future)
    session.commit()

    reminders = collect_due_reminders(session, now=now)

    assert [reminder.message for reminder in reminders] == ["Due reminder"]
    assert reminders[0].status == "sent"


def test_create_scheduler_registers_due_reminder_job():
    scheduler = create_scheduler()
    jobs = scheduler.get_jobs()
    assert len(jobs) == 1
    assert jobs[0].id == "due-reminders"
```

- [ ] **Step 2: Run scheduler test to verify it fails**

Run:

```bash
cd backend
pytest tests/test_scheduler_service.py -v
```

Expected: FAIL because `app.scheduler.service` does not exist.

- [ ] **Step 3: Implement scheduler service**

Create `backend/app/scheduler/service.py`:

```python
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session, select

from app.db.models import Reminder, utc_now
from app.db.session import engine


def collect_due_reminders(session: Session, now: datetime | None = None) -> list[Reminder]:
    current = now or utc_now()
    statement = (
        select(Reminder)
        .where(Reminder.status == "pending")
        .where(Reminder.remind_at <= current)
        .order_by(Reminder.remind_at)
    )
    reminders = list(session.exec(statement).all())
    for reminder in reminders:
        reminder.status = "sent"
        session.add(reminder)
    session.commit()
    for reminder in reminders:
        session.refresh(reminder)
    return reminders


def run_due_reminder_job() -> None:
    with Session(engine) as session:
        collect_due_reminders(session)


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        run_due_reminder_job,
        trigger="interval",
        seconds=60,
        id="due-reminders",
        replace_existing=True,
    )
    return scheduler
```

Create empty file:

```text
backend/app/scheduler/__init__.py
```

- [ ] **Step 4: Add scheduler configuration**

Modify `backend/app/config.py`:

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Daily Assistant"
    database_url: str = "sqlite:///./assistant.db"
    cors_origins: str = "http://localhost:3000"
    scheduler_enabled: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_prefix="ASSISTANT_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 5: Wire APScheduler into FastAPI lifecycle**

Modify `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_activity import router as activity_router
from app.api.routes_chat import router as chat_router
from app.api.routes_memory import router as memory_router
from app.api.routes_tasks import router as tasks_router
from app.config import get_settings
from app.db.session import create_db_and_tables
from app.scheduler.service import create_scheduler


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    scheduler = create_scheduler() if settings.scheduler_enabled else None

    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def on_startup() -> None:
        create_db_and_tables()
        if scheduler is not None:
            scheduler.start()

    @app.on_event("shutdown")
    def on_shutdown() -> None:
        if scheduler is not None and scheduler.running:
            scheduler.shutdown(wait=False)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(chat_router)
    app.include_router(tasks_router)
    app.include_router(memory_router)
    app.include_router(activity_router)
    return app


app = create_app()
```

- [ ] **Step 6: Run scheduler tests**

Run:

```bash
cd backend
pytest tests/test_scheduler_service.py -v
```

Expected: PASS for all tests in `test_scheduler_service.py`.

- [ ] **Step 7: Run all backend tests**

Run:

```bash
cd backend
pytest -v
```

Expected: PASS for all backend tests.

- [ ] **Step 8: Commit**

```bash
git add backend/app/config.py backend/app/main.py backend/app/scheduler backend/tests/test_scheduler_service.py
git commit -m "feat: add reminder scheduler service"
```

## Task 7: Frontend Project Scaffold

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/next.config.mjs`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tailwind.config.ts`
- Create: `frontend/postcss.config.mjs`
- Create: `frontend/app/globals.css`
- Create: `frontend/app/layout.tsx`
- Create: `frontend/lib/types.ts`
- Create: `frontend/lib/api.ts`

- [ ] **Step 1: Create frontend package**

Create `frontend/package.json`:

```json
{
  "name": "personal-daily-assistant-frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "lint": "next lint",
    "typecheck": "tsc --noEmit"
  },
  "dependencies": {
    "@types/node": "^22.10.0",
    "@types/react": "^19.0.0",
    "@types/react-dom": "^19.0.0",
    "next": "^15.1.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "typescript": "^5.7.0"
  },
  "devDependencies": {
    "autoprefixer": "^10.4.20",
    "postcss": "^8.4.49",
    "tailwindcss": "^3.4.17"
  }
}
```

- [ ] **Step 2: Add Next and TypeScript config**

Create `frontend/next.config.mjs`:

```javascript
const nextConfig = {};

export default nextConfig;
```

Create `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "es2022"],
    "allowJs": false,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./*"] }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
```

- [ ] **Step 3: Add Tailwind config and global styles**

Create `frontend/tailwind.config.ts`:

```typescript
import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: "#f7f7f4",
        ink: "#202124",
        muted: "#646a73",
        line: "#d9ddd7",
        accent: "#166a5c"
      }
    }
  },
  plugins: []
};

export default config;
```

Create `frontend/postcss.config.mjs`:

```javascript
const config = {
  plugins: {
    tailwindcss: {},
    autoprefixer: {}
  }
};

export default config;
```

Create `frontend/app/globals.css`:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

html,
body {
  margin: 0;
  min-height: 100%;
  background: #f7f7f4;
  color: #202124;
}

button,
input,
textarea {
  font: inherit;
}
```

- [ ] **Step 4: Add shared frontend types and API client**

Create `frontend/lib/types.ts`:

```typescript
export type ChatResponse = {
  conversation_id: string;
  response: string;
  pending_confirmation: boolean;
  draft_plan: { goal_title: string; tasks: string[] } | null;
};

export type TaskItem = {
  id: string;
  title: string;
  status: string;
  due_at: string | null;
};

export type GoalItem = {
  id: string;
  title: string;
  status: string;
};
```

Create `frontend/lib/api.ts`:

```typescript
import type { ChatResponse, GoalItem, TaskItem } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function sendChatMessage(message: string, conversationId?: string): Promise<ChatResponse> {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ message, conversation_id: conversationId })
  });
}

export function fetchTodayTasks(): Promise<TaskItem[]> {
  return request<TaskItem[]>("/api/tasks/today");
}

export function fetchGoals(): Promise<GoalItem[]> {
  return request<GoalItem[]>("/api/tasks/goals");
}
```

- [ ] **Step 5: Add root layout**

Create `frontend/app/layout.tsx`:

```tsx
import "./globals.css";

export const metadata = {
  title: "Personal Daily Assistant",
  description: "Personal daily assistant dashboard"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
```

- [ ] **Step 6: Install and typecheck**

Run:

```bash
cd frontend
npm install
npm run typecheck
```

Expected: TypeScript exits with code 0.

- [ ] **Step 7: Commit**

```bash
git add frontend
git commit -m "chore: scaffold Next.js frontend"
```

## Task 8: Dashboard UI and In-Dashboard Chat

**Files:**
- Create: `frontend/components/AppShell.tsx`
- Create: `frontend/components/ChatPanel.tsx`
- Create: `frontend/components/TaskList.tsx`
- Create: `frontend/components/StatusBadge.tsx`
- Create: `frontend/app/page.tsx`
- Create: `frontend/app/tasks/page.tsx`
- Create: `frontend/app/memory/page.tsx`
- Create: `frontend/app/activity/page.tsx`

- [ ] **Step 1: Add status badge component**

Create `frontend/components/StatusBadge.tsx`:

```tsx
type Props = {
  status: string;
};

export function StatusBadge({ status }: Props) {
  return (
    <span className="inline-flex min-h-7 items-center rounded-full border border-line bg-white px-3 text-sm text-muted">
      {status}
    </span>
  );
}
```

- [ ] **Step 2: Add app shell**

Create `frontend/components/AppShell.tsx`:

```tsx
import Link from "next/link";

const navItems = [
  { href: "/", label: "今日" },
  { href: "/tasks", label: "任务" },
  { href: "/memory", label: "记忆" },
  { href: "/activity", label: "活动" }
];

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="mx-auto grid min-h-screen max-w-7xl grid-cols-[220px_1fr] gap-6 px-6 py-6">
      <aside className="rounded-lg border border-line bg-white p-4">
        <h1 className="mb-6 text-xl font-semibold text-ink">日常助手</h1>
        <nav className="grid gap-2">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-md px-3 py-2 text-sm text-muted hover:bg-surface hover:text-ink"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>
      <section>{children}</section>
    </main>
  );
}
```

- [ ] **Step 3: Add task list component**

Create `frontend/components/TaskList.tsx`:

```tsx
import type { TaskItem } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

type Props = {
  tasks: TaskItem[];
};

export function TaskList({ tasks }: Props) {
  if (tasks.length === 0) {
    return (
      <div className="rounded-lg border border-line bg-white p-5 text-sm text-muted">
        今天还没有到期任务。
      </div>
    );
  }

  return (
    <div className="grid gap-3">
      {tasks.map((task) => (
        <article key={task.id} className="rounded-lg border border-line bg-white p-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="font-medium text-ink">{task.title}</h3>
              <p className="mt-1 text-sm text-muted">{task.due_at ?? "未设置截止时间"}</p>
            </div>
            <StatusBadge status={task.status} />
          </div>
        </article>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Add chat panel component**

Create `frontend/components/ChatPanel.tsx`:

```tsx
"use client";

import { FormEvent, useState } from "react";
import { sendChatMessage } from "@/lib/api";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export function ChatPanel() {
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isSending, setIsSending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (text.length === 0 || isSending) {
      return;
    }

    setInput("");
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", content: text }]);

    try {
      const response = await sendChatMessage(text, conversationId);
      setConversationId(response.conversation_id);
      setMessages((current) => [
        ...current,
        { role: "assistant", content: response.response }
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        { role: "assistant", content: "请求失败，请确认后端服务正在运行。" }
      ]);
    } finally {
      setIsSending(false);
    }
  }

  return (
    <section className="rounded-lg border border-line bg-white">
      <div className="border-b border-line px-4 py-3">
        <h2 className="font-semibold text-ink">聊天入口</h2>
      </div>
      <div className="grid min-h-80 content-start gap-3 p-4">
        {messages.length === 0 ? (
          <p className="text-sm text-muted">输入一句话创建任务或目标。</p>
        ) : null}
        {messages.map((message, index) => (
          <div
            key={`${message.role}-${index}`}
            className={
              message.role === "user"
                ? "ml-auto max-w-[80%] rounded-lg bg-accent px-3 py-2 text-sm text-white"
                : "mr-auto max-w-[80%] whitespace-pre-wrap rounded-lg bg-surface px-3 py-2 text-sm text-ink"
            }
          >
            {message.content}
          </div>
        ))}
      </div>
      <form onSubmit={onSubmit} className="flex gap-2 border-t border-line p-4">
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          className="min-h-11 flex-1 rounded-md border border-line px-3 outline-none focus:border-accent"
          aria-label="聊天输入"
        />
        <button
          type="submit"
          className="min-h-11 rounded-md bg-accent px-4 text-white disabled:opacity-60"
          disabled={isSending}
        >
          发送
        </button>
      </form>
    </section>
  );
}
```

- [ ] **Step 5: Add dashboard pages**

Create `frontend/app/page.tsx`:

```tsx
import { AppShell } from "@/components/AppShell";
import { ChatPanel } from "@/components/ChatPanel";
import { TaskList } from "@/components/TaskList";
import { fetchGoals, fetchTodayTasks } from "@/lib/api";

export default async function HomePage() {
  const [tasks, goals] = await Promise.all([fetchTodayTasks(), fetchGoals()]);

  return (
    <AppShell>
      <div className="grid gap-6">
        <header>
          <h2 className="text-2xl font-semibold text-ink">今日</h2>
          <p className="mt-1 text-sm text-muted">查看今天要推进的任务，并随手输入新事项。</p>
        </header>
        <div className="grid grid-cols-[1fr_420px] gap-6">
          <section className="grid gap-4">
            <h3 className="font-semibold text-ink">今日任务</h3>
            <TaskList tasks={tasks} />
            <h3 className="font-semibold text-ink">活跃目标</h3>
            <div className="grid gap-3">
              {goals.length === 0 ? (
                <div className="rounded-lg border border-line bg-white p-5 text-sm text-muted">
                  还没有活跃目标。
                </div>
              ) : (
                goals.map((goal) => (
                  <article key={goal.id} className="rounded-lg border border-line bg-white p-4">
                    <h4 className="font-medium text-ink">{goal.title}</h4>
                    <p className="mt-1 text-sm text-muted">{goal.status}</p>
                  </article>
                ))
              )}
            </div>
          </section>
          <ChatPanel />
        </div>
      </div>
    </AppShell>
  );
}
```

Create `frontend/app/tasks/page.tsx`:

```tsx
import { AppShell } from "@/components/AppShell";
import { TaskList } from "@/components/TaskList";
import { fetchTodayTasks } from "@/lib/api";

export default async function TasksPage() {
  const tasks = await fetchTodayTasks();
  return (
    <AppShell>
      <div className="grid gap-4">
        <h2 className="text-2xl font-semibold text-ink">任务</h2>
        <TaskList tasks={tasks} />
      </div>
    </AppShell>
  );
}
```

Create `frontend/app/memory/page.tsx`:

```tsx
import { AppShell } from "@/components/AppShell";

export default function MemoryPage() {
  return (
    <AppShell>
      <section className="rounded-lg border border-line bg-white p-5">
        <h2 className="text-2xl font-semibold text-ink">记忆</h2>
        <p className="mt-2 text-sm text-muted">V0 显示结构化记忆入口，编辑能力在后续任务中加入。</p>
      </section>
    </AppShell>
  );
}
```

Create `frontend/app/activity/page.tsx`:

```tsx
import { AppShell } from "@/components/AppShell";

export default function ActivityPage() {
  return (
    <AppShell>
      <section className="rounded-lg border border-line bg-white p-5">
        <h2 className="text-2xl font-semibold text-ink">活动</h2>
        <p className="mt-2 text-sm text-muted">V0 显示工具调用和助手动作入口，真实记录在工具任务中接入。</p>
      </section>
    </AppShell>
  );
}
```

- [ ] **Step 6: Run frontend typecheck**

Run:

```bash
cd frontend
npm run typecheck
```

Expected: TypeScript exits with code 0.

- [ ] **Step 7: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: Next.js production build exits with code 0.

- [ ] **Step 8: Commit**

```bash
git add frontend/app frontend/components frontend/lib
git commit -m "feat: add assistant dashboard"
```

## Task 9: Local Dev Orchestration and Final Verification

**Files:**
- Create: `docker-compose.yml`
- Modify: `backend/README.md`
- Create: `README.md`

- [ ] **Step 1: Add Docker Compose**

Create `docker-compose.yml`:

```yaml
services:
  backend:
    image: python:3.12-slim
    working_dir: /app/backend
    command: sh -c "pip install -e '.[dev]' && uvicorn app.main:app --host 0.0.0.0 --port 8000"
    ports:
      - "8000:8000"
    volumes:
      - .:/app
    environment:
      ASSISTANT_DATABASE_URL: sqlite:///./assistant.db
      ASSISTANT_CORS_ORIGINS: http://localhost:3000
      ASSISTANT_SCHEDULER_ENABLED: "true"

  frontend:
    image: node:22-slim
    working_dir: /app/frontend
    command: sh -c "npm install && npm run dev -- --hostname 0.0.0.0"
    ports:
      - "3000:3000"
    volumes:
      - .:/app
    environment:
      NEXT_PUBLIC_API_BASE_URL: http://localhost:8000
    depends_on:
      - backend
```

- [ ] **Step 2: Add root README**

Create `README.md`:

```markdown
# Personal Daily Assistant

Single-user daily assistant MVP with a FastAPI backend and Next.js dashboard.

## Run locally with Docker Compose

```bash
docker compose up
```

Open:

- Frontend: http://localhost:3000
- Backend health: http://localhost:8000/health

## Run backend manually

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

## Run frontend manually

```bash
cd frontend
npm install
npm run dev
```
```

- [ ] **Step 3: Update backend README**

Append to `backend/README.md`:

```markdown
## Tests

```bash
pytest -v
```
```

- [ ] **Step 4: Run backend verification**

Run:

```bash
cd backend
pytest -v
ruff check .
```

Expected: pytest exits with code 0 and ruff reports no violations.

- [ ] **Step 5: Run frontend verification**

Run:

```bash
cd frontend
npm run typecheck
npm run build
```

Expected: both commands exit with code 0.

- [ ] **Step 6: Run full stack manually**

Run:

```bash
docker compose up
```

Open:

```text
http://localhost:3000
```

Manual check:

- Page loads without runtime error.
- Dashboard shows Today, goals, and chat panel.
- Sending `提醒我给房东发消息` returns `已创建任务：提醒我给房东发消息`.
- Sending `帮我周五前搞定签证材料` returns a confirmation-style draft plan.

- [ ] **Step 7: Commit**

```bash
git add README.md backend/README.md docker-compose.yml
git commit -m "chore: add local dev orchestration"
```

## Self-Review Notes

Spec coverage:

- Product boundary: covered by V0 task/reminder loop and no external execution.
- Python backend: covered by FastAPI, SQLModel, APScheduler-compatible service boundary.
- Next.js frontend: covered by dashboard shell and in-dashboard chat.
- LangGraph-compatible workflow: covered by `AgentState`, `AgentWorkflow`, and `SimpleAgentWorkflow`.
- Data model: covered by SQLModel models for all MVP entities.
- Scheduler: covered by due reminder collection service.
- Tool runtime: model is present through `ToolCall`; real tools are planned for V2, outside this V0 plan.
- External chat adapters: adapter interface is named in V0 scope but connector implementation is outside V0.

Validation commands:

- Backend: `cd backend && pytest -v && ruff check .`
- Frontend: `cd frontend && npm run typecheck && npm run build`
- Full stack: `docker compose up`, then manual browser check at `http://localhost:3000`.
