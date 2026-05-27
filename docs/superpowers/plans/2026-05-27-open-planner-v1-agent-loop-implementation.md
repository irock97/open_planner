# Open Planner V1 Agent Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the V1 Claude Code style agent loop with multi-provider LLM abstraction, Tavily search, policy-gated tool execution, persisted human-in-the-loop requests, and structured frontend response blocks.

**Architecture:** Keep FastAPI as the only business backend and Next.js as a rendering/client-state layer. Add clear provider, search, tool, policy, and workflow modules; API handlers call `AgentWorkflow`, workflow nodes return state patches, and all tool execution goes through `PolicyGuard` before writes.

**Tech Stack:** Python 3.12, FastAPI, SQLModel, Pydantic, OpenAI SDK, Anthropic SDK, httpx, APScheduler, pytest, ruff, Next.js, React, TypeScript, Tailwind.

---

## Scope

This plan implements the reviewed V1 spec:

- Remove `ASSISTANT_` config prefix and add LLM/Search config.
- Add LLM provider interfaces and real provider adapters.
- Add search provider interface and Tavily adapter.
- Add `HumanRequest` persistence and extend `ToolCall` audit fields.
- Add tool schemas, tool executor, and policy guard.
- Add V1 workflow nodes and API response blocks.
- Add human request answer/pending endpoints.
- Update frontend chat to render structured blocks and human request cards.
- Preserve V0 task dashboard behavior.

Out of scope:

- LangGraph dependency.
- Streaming responses.
- Calendar, email, file, notes, payment, or form side effects.
- Multi-user auth.
- Alembic migrations.

## File Structure

Create or modify:

```text
backend/
  pyproject.toml
  app/
    config.py
    main.py
    agent/
      schemas.py
      workflow.py
      v1_nodes.py
      v1_workflow.py
    api/
      routes_chat.py
      routes_human_requests.py
    db/
      models.py
    human/
      __init__.py
      service.py
    llm/
      __init__.py
      schemas.py
      provider.py
      fake.py
      openai_provider.py
      anthropic_provider.py
      openai_compatible_provider.py
    memory/
      __init__.py
      service.py
    policy/
      __init__.py
      guard.py
      schemas.py
    search/
      __init__.py
      schemas.py
      provider.py
      tavily.py
      mock.py
    tools/
      __init__.py
      schemas.py
      executor.py
      task_tool.py
      goal_tool.py
      reminder_tool.py
      memory_tool.py
      search_tool.py
      human_tool.py
  tests/
    test_config.py
    test_human_service.py
    test_llm_providers.py
    test_search_provider.py
    test_policy_guard.py
    test_tool_executor.py
    test_v1_workflow.py
    test_api_v1_chat.py
frontend/
  components/
    ChatPanel.tsx
    AssistantBlock.tsx
    HumanRequestCard.tsx
  lib/
    api.ts
    types.ts
.env.example
docker-compose.yml
README.md
backend/README.md
```

Responsibility boundaries:

- `llm/*`: normalize model providers behind one interface.
- `search/*`: normalize search providers behind one interface.
- `tools/*`: execute internal capabilities only.
- `policy/*`: decide allow/clarify/choose/confirm/reject before execution.
- `human/*`: persist and answer human-in-the-loop requests.
- `agent/v1_*`: orchestrate node patches and workflow routing.
- `api/*`: request/response wiring only.
- `frontend/*`: render blocks and send user responses; no business policy.

---

## Task 1: Configuration And Dependencies

**Files:**
- Modify: `backend/pyproject.toml`
- Modify: `backend/app/config.py`
- Modify: `.env.example`
- Modify: `docker-compose.yml`
- Modify: `README.md`
- Modify: `backend/README.md`
- Test: `backend/tests/test_config.py`

- [ ] **Step 1: Write config tests**

Create `backend/tests/test_config.py`:

```python
from app.config import Settings


def test_settings_read_unprefixed_keys(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001")
    monkeypatch.setenv("SCHEDULER_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "openai_compatible")
    monkeypatch.setenv("LLM_MODEL", "deepseek-chat")
    monkeypatch.setenv("OPENAI_COMPATIBLE_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("OPENAI_COMPATIBLE_API_KEY", "secret")
    monkeypatch.setenv("TAVILY_API_KEY", "tavily-secret")

    settings = Settings()

    assert settings.database_url == "sqlite:///./test.db"
    assert settings.cors_origins == "http://localhost:3000,http://localhost:3001"
    assert settings.scheduler_enabled is True
    assert settings.llm_provider == "openai_compatible"
    assert settings.llm_model == "deepseek-chat"
    assert settings.openai_compatible_base_url == "https://api.deepseek.com"
    assert settings.openai_compatible_api_key == "secret"
    assert settings.tavily_api_key == "tavily-secret"
```

- [ ] **Step 2: Run failing test**

Run:

```bash
cd backend
pytest tests/test_config.py -v
```

Expected: fails because new settings fields and unprefixed config are not implemented.

- [ ] **Step 3: Add dependencies**

Modify `backend/pyproject.toml` dependencies:

```toml
dependencies = [
  "anthropic>=0.40.0",
  "apscheduler>=3.10.4",
  "fastapi>=0.115.0",
  "httpx>=0.27.0",
  "openai>=1.57.0",
  "pydantic-settings>=2.6.0",
  "sqlmodel>=0.0.22",
  "uvicorn[standard]>=0.30.0"
]
```

- [ ] **Step 4: Update settings**

Modify `backend/app/config.py`:

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Daily Assistant"
    database_url: str = "sqlite:///./assistant.db"
    cors_origins: str = "http://localhost:3000"
    scheduler_enabled: bool = False

    llm_provider: str = "openai"
    llm_model: str = "gpt-4.1-mini"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    openai_compatible_base_url: str | None = None
    openai_compatible_api_key: str | None = None
    openai_compatible_model: str = "deepseek-chat"
    tavily_api_key: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 5: Update env examples and compose**

Update `.env.example`:

```env
DATABASE_URL=sqlite:///./assistant.db
CORS_ORIGINS=http://localhost:3000
SCHEDULER_ENABLED=false

LLM_PROVIDER=openai
LLM_MODEL=gpt-4.1-mini

OPENAI_API_KEY=
ANTHROPIC_API_KEY=

OPENAI_COMPATIBLE_BASE_URL=https://api.deepseek.com
OPENAI_COMPATIBLE_API_KEY=
OPENAI_COMPATIBLE_MODEL=deepseek-chat

TAVILY_API_KEY=

NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Update `docker-compose.yml` backend environment to use unprefixed keys:

```yaml
environment:
  DATABASE_URL: sqlite:///./assistant.db
  CORS_ORIGINS: http://localhost:3000
  SCHEDULER_ENABLED: "true"
```

- [ ] **Step 6: Run config tests**

Run:

```bash
cd backend
pytest tests/test_config.py -v
```

Expected: passes.

- [ ] **Step 7: Commit**

```bash
git add backend/pyproject.toml backend/app/config.py .env.example docker-compose.yml README.md backend/README.md backend/tests/test_config.py
git commit -m "chore: add v1 configuration"
```

---

## Task 2: Persistence For Human Requests And Tool Audit

**Files:**
- Modify: `backend/app/db/models.py`
- Create: `backend/app/human/__init__.py`
- Create: `backend/app/human/service.py`
- Test: `backend/tests/test_human_service.py`
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: Write model and service tests**

Append to `backend/tests/test_models.py`:

```python
from app.db.models import HumanRequest, ToolCall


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
```

Create `backend/tests/test_human_service.py`:

```python
from datetime import UTC, datetime, timedelta

import pytest
from sqlmodel import Session

from app.db.models import HumanRequest
from app.human.service import answer_human_request, create_human_request, get_pending_human_request


def test_create_and_get_pending_human_request(session: Session):
    request = create_human_request(
        session,
        conversation_id="c1",
        kind="confirm",
        prompt="确认创建 1 个任务？",
        options=[{"label": "确认", "value": "confirm"}],
    )

    pending = get_pending_human_request(session)

    assert pending is not None
    assert pending.id == request.id
    assert pending.status == "pending"


def test_answer_human_request_once(session: Session):
    request = create_human_request(
        session,
        conversation_id="c1",
        kind="confirm",
        prompt="确认？",
        options=[],
    )

    answered = answer_human_request(session, request.id, {"confirmed": True})

    assert answered.status == "answered"
    assert answered.response == {"confirmed": True}

    with pytest.raises(ValueError, match="not pending"):
        answer_human_request(session, request.id, {"confirmed": True})


def test_get_pending_expires_old_request(session: Session):
    request = HumanRequest(
        conversation_id="c1",
        kind="confirm",
        prompt="确认？",
        options=[],
        updated_at=datetime.now(UTC) - timedelta(hours=25),
    )
    session.add(request)
    session.commit()

    assert get_pending_human_request(session) is None
    expired = session.get(HumanRequest, request.id)
    assert expired is not None
    assert expired.status == "expired"
```

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_models.py tests/test_human_service.py -v
```

Expected: fails because `HumanRequest` and human service do not exist.

- [ ] **Step 3: Add models**

Modify `backend/app/db/models.py`:

```python
class HumanRequest(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str = Field(foreign_key="conversation.id")
    kind: str
    prompt: str
    options: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    status: str = "pending"
    response: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
```

Extend `ToolCall`:

```python
class ToolCall(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str | None = Field(default=None, foreign_key="conversation.id")
    human_request_id: str | None = Field(default=None, foreign_key="humanrequest.id")
    tool_name: str
    action_name: str | None = None
    risk_level: str | None = None
    requires_confirmation: bool = False
    policy_decision: str | None = None
    input: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    output_summary: str | None = None
    error_message: str | None = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)
```

- [ ] **Step 4: Add human service**

Create `backend/app/human/service.py`:

```python
from datetime import timedelta
from typing import Any

from sqlmodel import Session, select

from app.db.models import HumanRequest, utc_now

HUMAN_REQUEST_TTL = timedelta(hours=24)


def create_human_request(
    session: Session,
    conversation_id: str,
    kind: str,
    prompt: str,
    options: list[dict[str, Any]],
) -> HumanRequest:
    request = HumanRequest(
        conversation_id=conversation_id,
        kind=kind,
        prompt=prompt,
        options=options,
    )
    session.add(request)
    session.commit()
    session.refresh(request)
    return request


def get_pending_human_request(session: Session) -> HumanRequest | None:
    statement = (
        select(HumanRequest)
        .where(HumanRequest.status == "pending")
        .order_by(HumanRequest.updated_at.desc())
    )
    request = session.exec(statement).first()
    if request is None:
        return None
    if utc_now() - request.updated_at > HUMAN_REQUEST_TTL:
        request.status = "expired"
        request.updated_at = utc_now()
        session.add(request)
        session.commit()
        return None
    return request


def answer_human_request(
    session: Session,
    request_id: str,
    response: dict[str, Any],
) -> HumanRequest:
    request = session.get(HumanRequest, request_id)
    if request is None:
        raise ValueError(f"Human request not found: {request_id}")
    if request.status != "pending":
        raise ValueError(f"Human request is not pending: {request_id}")
    if utc_now() - request.updated_at > HUMAN_REQUEST_TTL:
        request.status = "expired"
        request.updated_at = utc_now()
        session.add(request)
        session.commit()
        raise ValueError(f"Human request expired: {request_id}")
    request.status = "answered"
    request.response = response
    request.updated_at = utc_now()
    session.add(request)
    session.commit()
    session.refresh(request)
    return request
```

Create `backend/app/human/__init__.py`.

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_models.py tests/test_human_service.py -v
```

Expected: passes.

- [ ] **Step 6: Commit**

```bash
git add backend/app/db/models.py backend/app/human backend/tests/test_models.py backend/tests/test_human_service.py
git commit -m "feat: add human request persistence"
```

---

## Task 3: LLM Provider Abstraction

**Files:**
- Create: `backend/app/llm/__init__.py`
- Create: `backend/app/llm/schemas.py`
- Create: `backend/app/llm/provider.py`
- Create: `backend/app/llm/fake.py`
- Create: `backend/app/llm/openai_provider.py`
- Create: `backend/app/llm/anthropic_provider.py`
- Create: `backend/app/llm/openai_compatible_provider.py`
- Test: `backend/tests/test_llm_providers.py`

- [ ] **Step 1: Write provider tests**

Create `backend/tests/test_llm_providers.py`:

```python
from app.llm.fake import FakeLLMProvider
from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.llm.schemas import LLMMessage, LLMRequest


def test_fake_provider_returns_normalized_response():
    provider = FakeLLMProvider(parsed={"kind": "question"}, text="ok")

    response = provider.generate(
        LLMRequest(
            purpose="understand_request",
            messages=[LLMMessage(role="user", content="hello")],
        )
    )

    assert response.text == "ok"
    assert response.parsed == {"kind": "question"}
    assert response.raw["provider"] == "fake"


def test_openai_compatible_provider_keeps_deepseek_config():
    provider = OpenAICompatibleProvider(
        api_key="secret",
        base_url="https://api.deepseek.com",
        model="deepseek-chat",
    )

    assert provider.name == "openai_compatible"
    assert provider.model == "deepseek-chat"
    assert provider.base_url == "https://api.deepseek.com"
    assert provider.capabilities.supports_json_mode is True
```

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_llm_providers.py -v
```

Expected: fails because `app.llm` does not exist.

- [ ] **Step 3: Add schemas and protocol**

Create `backend/app/llm/schemas.py`:

```python
from typing import Any, Literal

from pydantic import BaseModel, Field


class LLMCapabilities(BaseModel):
    supports_structured_output: bool = False
    supports_json_mode: bool = False
    supports_tool_calling: bool = False
    supports_streaming: bool = False


class LLMMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class LLMRequest(BaseModel):
    purpose: Literal["understand_request", "plan_steps", "respond", "repair_json"]
    messages: list[LLMMessage]
    response_schema: dict[str, Any] | None = None
    temperature: float = 0.2
    max_tokens: int | None = None


class LLMResponse(BaseModel):
    text: str
    parsed: dict[str, Any] | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
    usage: LLMUsage | None = None
    finish_reason: str | None = None
```

Create `backend/app/llm/provider.py`:

```python
from typing import Protocol

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse


class LLMProvider(Protocol):
    name: str
    capabilities: LLMCapabilities

    def generate(self, request: LLMRequest) -> LLMResponse:
        raise NotImplementedError
```

- [ ] **Step 4: Add fake provider**

Create `backend/app/llm/fake.py`:

```python
from typing import Any

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse


class FakeLLMProvider:
    name = "fake"
    capabilities = LLMCapabilities(
        supports_structured_output=True,
        supports_json_mode=True,
    )

    def __init__(self, parsed: dict[str, Any] | None = None, text: str = ""):
        self.parsed = parsed
        self.text = text
        self.requests: list[LLMRequest] = []

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        return LLMResponse(
            text=self.text,
            parsed=self.parsed,
            raw={"provider": self.name},
        )
```

- [ ] **Step 5: Add provider adapters**

Create `backend/app/llm/openai_provider.py`, `backend/app/llm/anthropic_provider.py`, and `backend/app/llm/openai_compatible_provider.py`. Keep implementation minimal and normalized. Provider code must not be called in unit tests without mocks.

The OpenAI-compatible provider constructor must support DeepSeek:

```python
from openai import OpenAI

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse


class OpenAICompatibleProvider:
    name = "openai_compatible"
    capabilities = LLMCapabilities(supports_json_mode=True)

    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def generate(self, request: LLMRequest) -> LLMResponse:
        messages = [message.model_dump() for message in request.messages]
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            response_format={"type": "json_object"} if request.response_schema else None,
        )
        text = response.choices[0].message.content or ""
        return LLMResponse(
            text=text,
            raw=response.model_dump(),
            finish_reason=response.choices[0].finish_reason,
        )
```

- [ ] **Step 6: Run tests**

```bash
cd backend
pytest tests/test_llm_providers.py -v
ruff check app/llm tests/test_llm_providers.py
```

Expected: passes.

- [ ] **Step 7: Commit**

```bash
git add backend/app/llm backend/tests/test_llm_providers.py
git commit -m "feat: add llm provider abstraction"
```

---

## Task 4: Search Provider And Tavily Adapter

**Files:**
- Create: `backend/app/search/__init__.py`
- Create: `backend/app/search/schemas.py`
- Create: `backend/app/search/provider.py`
- Create: `backend/app/search/mock.py`
- Create: `backend/app/search/tavily.py`
- Test: `backend/tests/test_search_provider.py`

- [ ] **Step 1: Write tests**

Create `backend/tests/test_search_provider.py`:

```python
import httpx

from app.search.mock import MockSearchProvider
from app.search.schemas import SearchRequest, SearchResult
from app.search.tavily import TavilySearchProvider


def test_mock_search_provider_returns_results():
    provider = MockSearchProvider(
        results=[SearchResult(title="Result", url="https://example.com", snippet="Snippet")]
    )

    response = provider.search(SearchRequest(query="test"))

    assert response.query == "test"
    assert response.results[0].url == "https://example.com"


def test_tavily_response_mapping():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Tavily Result",
                        "url": "https://example.com/a",
                        "content": "Short content",
                        "published_date": "2026-05-27",
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = TavilySearchProvider(api_key="secret", client=client)

    response = provider.search(SearchRequest(query="open planner", max_results=1))

    assert response.results[0].title == "Tavily Result"
    assert response.results[0].snippet == "Short content"
```

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_search_provider.py -v
```

Expected: fails because search modules do not exist.

- [ ] **Step 3: Add schemas and providers**

Create `backend/app/search/schemas.py`:

```python
from datetime import datetime

from pydantic import BaseModel


class SearchRequest(BaseModel):
    query: str
    max_results: int = 5
    topic: str | None = None
    recency_days: int | None = None


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    published_at: datetime | None = None
    source: str | None = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
```

Create `backend/app/search/provider.py`:

```python
from typing import Protocol

from app.search.schemas import SearchRequest, SearchResponse


class SearchProvider(Protocol):
    name: str

    def search(self, request: SearchRequest) -> SearchResponse:
        raise NotImplementedError
```

Create `backend/app/search/mock.py` and `backend/app/search/tavily.py` using `httpx.Client`.

- [ ] **Step 4: Run tests**

```bash
cd backend
pytest tests/test_search_provider.py -v
ruff check app/search tests/test_search_provider.py
```

Expected: passes.

- [ ] **Step 5: Commit**

```bash
git add backend/app/search backend/tests/test_search_provider.py
git commit -m "feat: add search provider abstraction"
```

---

## Task 5: Tool Schemas, PolicyGuard, And ToolExecutor

**Files:**
- Create: `backend/app/policy/__init__.py`
- Create: `backend/app/policy/schemas.py`
- Create: `backend/app/policy/guard.py`
- Create: `backend/app/tools/schemas.py`
- Create: `backend/app/tools/executor.py`
- Create: `backend/app/tools/task_tool.py`
- Create: `backend/app/tools/goal_tool.py`
- Create: `backend/app/tools/reminder_tool.py`
- Create: `backend/app/tools/memory_tool.py`
- Create: `backend/app/tools/search_tool.py`
- Create: `backend/app/tools/human_tool.py`
- Test: `backend/tests/test_policy_guard.py`
- Test: `backend/tests/test_tool_executor.py`

- [ ] **Step 1: Write PolicyGuard tests**

Create `backend/tests/test_policy_guard.py`:

```python
from app.policy.guard import PolicyGuard
from app.policy.schemas import PolicyDecision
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
```

- [ ] **Step 2: Write executor smoke test**

Create `backend/tests/test_tool_executor.py`:

```python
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
```

- [ ] **Step 3: Run failing tests**

```bash
cd backend
pytest tests/test_policy_guard.py tests/test_tool_executor.py -v
```

Expected: fails because policy/tools modules do not exist.

- [ ] **Step 4: Add schemas**

Create `backend/app/tools/schemas.py`:

```python
from typing import Any, Literal

from pydantic import BaseModel, Field


RiskLevel = Literal["read", "low_write", "confirm_required", "unsupported_or_external"]
ToolStatus = Literal["success", "failed", "requires_human", "rejected"]


class PlannedToolCall(BaseModel):
    tool_name: str
    action_name: str
    payload: dict[str, Any] = Field(default_factory=dict)
    risk_level: RiskLevel
    reason: str


class ToolResult(BaseModel):
    status: ToolStatus
    output: dict[str, Any] = Field(default_factory=dict)
    summary: str = ""
    error_message: str | None = None
    changed_resources: list[str] = Field(default_factory=list)
```

Create `backend/app/policy/schemas.py`:

```python
from typing import Literal

from pydantic import BaseModel


PolicyDecisionValue = Literal["allow", "clarify", "choose", "confirm", "reject"]


class PolicyDecision(BaseModel):
    decision: PolicyDecisionValue
    reason: str
```

- [ ] **Step 5: Add PolicyGuard**

Create `backend/app/policy/guard.py`:

```python
from app.policy.schemas import PolicyDecision
from app.tools.schemas import PlannedToolCall


class PolicyGuard:
    unsupported_tools = {"file_tool", "calendar_tool", "email_tool", "notes_tool"}

    def evaluate(self, call: PlannedToolCall) -> PolicyDecision:
        if call.tool_name in self.unsupported_tools:
            return PolicyDecision(decision="reject", reason="Tool is not supported in V1")
        if call.tool_name == "memory_tool" and call.action_name == "save_memory":
            return PolicyDecision(decision="confirm", reason="Saving memory requires confirmation")
        if call.risk_level == "read":
            return PolicyDecision(decision="allow", reason="Read-only action")
        if call.risk_level == "low_write":
            if self._has_required_payload(call):
                return PolicyDecision(decision="allow", reason="Low-risk single write")
            return PolicyDecision(decision="clarify", reason="Missing required fields")
        if call.risk_level == "confirm_required":
            return PolicyDecision(decision="confirm", reason="Action requires confirmation")
        return PolicyDecision(decision="reject", reason="Unsupported or external action")

    def _has_required_payload(self, call: PlannedToolCall) -> bool:
        if call.action_name in {"create_task", "create_reminder"}:
            return bool(call.payload.get("title") or call.payload.get("message"))
        return True
```

- [ ] **Step 6: Add minimal ToolExecutor**

Create `backend/app/tools/executor.py` with policy evaluation, `ToolCall` audit creation, dispatch for `task_tool.create_task`, and clear rejected/confirm/clarify results. In this task, any tool/action pair not explicitly implemented must return `ToolResult(status="failed", error_message="Tool action is not implemented")` and persist a failed `ToolCall`; it must not silently succeed.

- [ ] **Step 7: Run tests**

```bash
cd backend
pytest tests/test_policy_guard.py tests/test_tool_executor.py -v
ruff check app/policy app/tools tests/test_policy_guard.py tests/test_tool_executor.py
```

Expected: passes.

- [ ] **Step 8: Commit**

```bash
git add backend/app/policy backend/app/tools backend/tests/test_policy_guard.py backend/tests/test_tool_executor.py
git commit -m "feat: add policy gated tool execution"
```

---

## Task 6: Memory And Task Service Expansion

**Files:**
- Modify: `backend/app/tasks/service.py`
- Create or Modify: `backend/app/memory/service.py`
- Test: `backend/tests/test_task_service.py`
- Test: `backend/tests/test_memory_service.py`

- [ ] **Step 1: Add service tests**

Add tests for:

```python
def test_find_task_by_title_returns_unique_match(...): ...
def test_update_task_due_at(...): ...
def test_create_reminder_for_task(...): ...
def test_memory_save_and_list(...): ...
def test_memory_update_existing_key(...): ...
```

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_task_service.py tests/test_memory_service.py -v
```

Expected: fails for missing service methods.

- [ ] **Step 3: Implement services**

Add focused service functions:

```python
def list_open_tasks(session: Session) -> list[Task]: ...
def find_tasks_by_title(session: Session, query: str) -> list[Task]: ...
def update_task(session: Session, task_id: str, **changes: object) -> Task: ...
def create_reminder(session: Session, message: str, remind_at: datetime, task_id: str | None = None, goal_id: str | None = None) -> Reminder: ...
```

Create `backend/app/memory/service.py`:

```python
from typing import Any

from sqlmodel import Session, select

from app.db.models import Memory, utc_now


def list_memories(session: Session) -> list[Memory]:
    return list(session.exec(select(Memory).order_by(Memory.updated_at.desc())).all())


def save_memory(
    session: Session,
    key: str,
    value: dict[str, Any],
    category: str,
    confidence: float = 1.0,
) -> Memory:
    existing = session.exec(select(Memory).where(Memory.key == key)).first()
    if existing is not None:
        existing.value = value
        existing.category = category
        existing.confidence = confidence
        existing.updated_at = utc_now()
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing
    memory = Memory(key=key, value=value, category=category, confidence=confidence)
    session.add(memory)
    session.commit()
    session.refresh(memory)
    return memory
```

- [ ] **Step 4: Run tests**

```bash
cd backend
pytest tests/test_task_service.py tests/test_memory_service.py -v
ruff check app/tasks app/memory tests/test_task_service.py tests/test_memory_service.py
```

Expected: passes.

- [ ] **Step 5: Commit**

```bash
git add backend/app/tasks/service.py backend/app/memory backend/tests/test_task_service.py backend/tests/test_memory_service.py
git commit -m "feat: expand task and memory services"
```

---

## Task 7: V1 Agent Schemas And Node Functions

**Files:**
- Modify: `backend/app/agent/schemas.py`
- Create: `backend/app/agent/v1_nodes.py`
- Test: `backend/tests/test_v1_workflow.py`

- [ ] **Step 1: Write node tests**

Create tests for:

```python
def test_understand_request_returns_patch_from_mock_llm(...): ...
def test_plan_steps_returns_planned_tool_calls(...): ...
def test_node_functions_do_not_mutate_original_state(...): ...
```

Use `FakeLLMProvider` with canned `parsed` values.

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_v1_workflow.py -v
```

Expected: fails because V1 schemas and nodes are not implemented.

- [ ] **Step 3: Add schemas**

Extend `backend/app/agent/schemas.py` with:

```python
class AssistantMessageBlock(BaseModel):
    type: Literal["text", "search_results", "action_summary", "human_request", "unsupported", "error"]
    content: dict[str, Any]


class RequestUnderstanding(BaseModel):
    user_goal: str
    request_kind: str
    required_capabilities: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    needs_search: bool = False
    needs_internal_action: bool = False
    confidence: float = 1.0
    unsupported_reason: str | None = None
```

Add V1 fields to `AgentState`:

```python
understanding: dict[str, Any] | None = None
context: dict[str, Any] = Field(default_factory=dict)
planned_tool_calls: list[dict[str, Any]] = Field(default_factory=list)
message_blocks: list[dict[str, Any]] = Field(default_factory=list)
human_request_id: str | None = None
changed_resources: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Implement node functions**

Create pure patch-returning functions in `backend/app/agent/v1_nodes.py`:

```python
def understand_request(state: AgentState, llm: LLMProvider) -> dict[str, Any]: ...
def gather_context(state: AgentState, search_provider: SearchProvider | None = None) -> dict[str, Any]: ...
def plan_steps(state: AgentState, llm: LLMProvider) -> dict[str, Any]: ...
def respond(state: AgentState, llm: LLMProvider | None = None) -> dict[str, Any]: ...
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_v1_workflow.py -v
ruff check app/agent tests/test_v1_workflow.py
```

Expected: passes for node-level tests.

- [ ] **Step 6: Commit**

```bash
git add backend/app/agent/schemas.py backend/app/agent/v1_nodes.py backend/tests/test_v1_workflow.py
git commit -m "feat: add v1 agent nodes"
```

---

## Task 8: V1 Workflow Orchestrator

**Files:**
- Create: `backend/app/agent/v1_workflow.py`
- Modify: `backend/app/agent/workflow.py`
- Test: `backend/tests/test_v1_workflow.py`

- [ ] **Step 1: Add workflow tests**

Add tests:

```python
def test_v1_workflow_executes_low_risk_task(...): ...
def test_v1_workflow_creates_human_request_for_goal_plan(...): ...
def test_v1_workflow_rejects_file_tool(...): ...
def test_v1_workflow_stops_current_turn_on_confirm_request(...): ...
```

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_v1_workflow.py -v
```

Expected: fails because `V1AgentWorkflow` does not exist.

- [ ] **Step 3: Implement orchestrator**

Create `backend/app/agent/v1_workflow.py`:

```python
from sqlmodel import Session

from app.agent.schemas import AgentState
from app.agent.v1_nodes import gather_context, plan_steps, respond, understand_request
from app.llm.provider import LLMProvider
from app.search.provider import SearchProvider
from app.tools.executor import ToolExecutor


class V1AgentWorkflow:
    def __init__(
        self,
        session: Session,
        llm: LLMProvider,
        tool_executor: ToolExecutor,
        search_provider: SearchProvider | None = None,
    ):
        self.session = session
        self.llm = llm
        self.tool_executor = tool_executor
        self.search_provider = search_provider

    def run(self, state: AgentState) -> AgentState:
        state = self._merge(state, understand_request(state, self.llm))
        state = self._merge(state, gather_context(state, self.search_provider))
        state = self._merge(state, plan_steps(state, self.llm))
        state = self._execute_planned_calls(state)
        state = self._merge(state, respond(state, self.llm))
        return state

    def _merge(self, state: AgentState, patch: dict) -> AgentState:
        return state.model_copy(update=patch)
```

Implement `_execute_planned_calls()` according to the spec decision table.

- [ ] **Step 4: Run workflow tests**

```bash
cd backend
pytest tests/test_v1_workflow.py -v
ruff check app/agent tests/test_v1_workflow.py
```

Expected: passes.

- [ ] **Step 5: Commit**

```bash
git add backend/app/agent/v1_workflow.py backend/app/agent/workflow.py backend/tests/test_v1_workflow.py
git commit -m "feat: add v1 agent workflow"
```

---

## Task 9: Chat And Human Request APIs

**Files:**
- Modify: `backend/app/api/routes_chat.py`
- Create: `backend/app/api/routes_human_requests.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_api_v1_chat.py`
- Modify: `backend/tests/conftest.py` if needed

- [ ] **Step 1: Write API tests**

Create `backend/tests/test_api_v1_chat.py`:

```python
from fastapi.testclient import TestClient


def test_chat_returns_message_blocks(client: TestClient):
    response = client.post("/api/chat", json={"message": "你好"})

    assert response.status_code == 200
    body = response.json()
    assert "conversation_id" in body
    assert isinstance(body["messages"], list)
    assert body["human_request"] is None


def test_pending_human_request_can_be_restored(client: TestClient):
    response = client.post("/api/chat", json={"message": "帮我周五前准备签证材料"})
    body = response.json()

    if body["human_request"] is None:
        raise AssertionError("Expected human request for goal decomposition")

    pending = client.get("/api/human-requests/pending")

    assert pending.status_code == 200
    assert pending.json()["id"] == body["human_request"]["id"]
```

- [ ] **Step 2: Run failing tests**

```bash
cd backend
pytest tests/test_api_v1_chat.py -v
```

Expected: fails because API still returns V0 shape.

- [ ] **Step 3: Update chat response schemas**

Modify `routes_chat.py` to return:

```python
class ChatResponse(BaseModel):
    conversation_id: str
    messages: list[AssistantMessageBlock]
    human_request: HumanRequestResponse | None
    changed_resources: list[str]
```

Keep `messages` as only the blocks from this interaction.

- [ ] **Step 4: Add human request routes**

Create `routes_human_requests.py` with:

- `GET /api/human-requests/pending`
- `POST /api/human-requests/{request_id}/answer`

The answer route must reject already answered, cancelled, or expired requests.

- [ ] **Step 5: Wire routes in `main.py`**

```python
from app.api.routes_human_requests import router as human_requests_router

app.include_router(human_requests_router)
```

- [ ] **Step 6: Run API tests**

```bash
cd backend
pytest tests/test_api_v1_chat.py tests/test_api_chat.py -v
ruff check app/api tests/test_api_v1_chat.py
```

Expected: new V1 tests pass. Update or remove obsolete V0 response-shape assertions in `test_api_chat.py`.

- [ ] **Step 7: Commit**

```bash
git add backend/app/api backend/app/main.py backend/tests/test_api_v1_chat.py backend/tests/test_api_chat.py
git commit -m "feat: add v1 chat api"
```

---

## Task 10: Frontend Structured Chat UI

**Files:**
- Modify: `frontend/lib/types.ts`
- Modify: `frontend/lib/api.ts`
- Create: `frontend/components/AssistantBlock.tsx`
- Create: `frontend/components/HumanRequestCard.tsx`
- Modify: `frontend/components/ChatPanel.tsx`

- [ ] **Step 1: Update TypeScript types**

Modify `frontend/lib/types.ts`:

```ts
export type AssistantMessageBlock = {
  type: "text" | "search_results" | "action_summary" | "human_request" | "unsupported" | "error";
  content: Record<string, unknown>;
};

export type HumanRequest = {
  id: string;
  kind: "clarify" | "confirm" | "choose";
  prompt: string;
  options: Array<{ label: string; value: string; payload?: Record<string, unknown> }>;
  status: string;
};

export type ChatResponse = {
  conversation_id: string;
  messages: AssistantMessageBlock[];
  human_request: HumanRequest | null;
  changed_resources: string[];
};
```

- [ ] **Step 2: Update API client**

Modify `frontend/lib/api.ts`:

```ts
export function answerHumanRequest(
  requestId: string,
  response: Record<string, unknown>
): Promise<ChatResponse> {
  return request<ChatResponse>(`/api/human-requests/${requestId}/answer`, {
    method: "POST",
    body: JSON.stringify({ response })
  });
}

export function fetchPendingHumanRequest(): Promise<HumanRequest | null> {
  return request<HumanRequest | null>("/api/human-requests/pending");
}
```

- [ ] **Step 3: Add rendering components**

Create `AssistantBlock.tsx` to render text, sources, action summaries, unsupported, and error blocks.

Create `HumanRequestCard.tsx` with confirm/cancel/choice actions.

- [ ] **Step 4: Update ChatPanel**

`ChatPanel` should:

- Store blocks rather than single assistant strings.
- Append returned `messages`; do not replace transcript.
- Render `human_request` card when present.
- Call `answerHumanRequest()` for confirm/cancel/choose.
- Fetch pending human request on mount.

- [ ] **Step 5: Run frontend validation**

```bash
cd frontend
npm run typecheck
npm run build
```

Expected: both pass.

- [ ] **Step 6: Commit**

```bash
git add frontend/lib frontend/components
git commit -m "feat: render v1 chat blocks"
```

---

## Task 11: End-to-End Backend Verification

**Files:**
- Modify tests as needed only for V1 response shape.

- [ ] **Step 1: Run focused backend test suite**

```bash
cd backend
pytest tests/test_config.py tests/test_human_service.py tests/test_llm_providers.py tests/test_search_provider.py tests/test_policy_guard.py tests/test_tool_executor.py tests/test_v1_workflow.py tests/test_api_v1_chat.py -v
```

Expected: all pass.

- [ ] **Step 2: Run full backend test suite**

```bash
cd backend
pytest -v
ruff check .
```

Expected: all pass.

- [ ] **Step 3: Commit any test fixes**

```bash
git add backend
git commit -m "test: verify v1 backend flow"
```

Skip commit if there are no changes.

---

## Task 12: Manual Full-Stack Verification

**Files:**
- No planned file changes unless manual testing reveals defects.

- [ ] **Step 1: Start backend**

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

Expected: backend starts on `http://localhost:8000`.

- [ ] **Step 2: Start frontend**

```bash
cd frontend
npm run dev
```

Expected: frontend starts on `http://localhost:3000`.

- [ ] **Step 3: Verify scenarios in browser**

Use the dashboard chat:

```text
你好
```

Expected: text block response.

```text
提醒我明天 10 点交房租
```

Expected: one low-risk action summary or clear clarification if date parsing is incomplete.

```text
帮我周五前准备签证材料
```

Expected: confirmation card; confirm creates records once.

```text
记住我喜欢早上处理重要任务
```

Expected: confirmation card for memory write.

```text
帮我修改这个文件
```

Expected: unsupported block with draft-only alternative.

- [ ] **Step 4: Verify refresh recovery**

Create a confirm card, refresh the page, and confirm that `GET /api/human-requests/pending` restores it.

- [ ] **Step 5: Stop servers and commit fixes**

If fixes were needed:

```bash
git add backend frontend
git commit -m "fix: polish v1 manual verification issues"
```

---

## Final Verification

Run from repository root:

```bash
cd backend
pytest -v
ruff check .
cd ../frontend
npm run typecheck
npm run build
```

Expected:

- Backend tests pass.
- Ruff passes.
- TypeScript passes.
- Next build passes.

Known manual caveat:

- Real OpenAI, Anthropic, DeepSeek, and Tavily calls require API keys. Unit tests must not require real keys.
- If API keys are absent, manual browser testing should use fake/mock provider mode or deterministic fallback behavior implemented by the worker.
