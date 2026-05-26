# Personal Daily Assistant Agent Design

## Summary

Build a personal "Agent OS" for daily assistance. The system has one shared backend and multiple user-facing entry points: a chat entry for quick capture and a web dashboard for review, editing, and control. The first shippable version includes an in-dashboard chat entry; external chat adapters can be added after the core loop works.

The MVP focuses on a task loop plus light execution loop:

- Understand natural-language requests.
- Ask for missing information when needed.
- Convert requests into goals, tasks, reminders, or drafts.
- Require confirmation before batch changes or external actions.
- Track all task state, reminders, and tool calls in structured storage.

This is a single-user product. Team collaboration, multi-tenant permissions, plugin marketplace, and high-risk autonomous execution are outside the MVP.

## Product Boundary

The assistant should feel like a reliable personal affairs hub, not a fully autonomous external actor.

In scope:

- Natural-language creation of goals, tasks, and reminders.
- Goal decomposition into actionable tasks.
- Clarifying questions for missing deadlines, constraints, or execution details.
- Daily summaries and suggestions.
- Lightweight web search.
- Draft generation for documents, messages, or checklists.
- Web dashboard for task review and manual edits.
- Structured personal memory for preferences and rules.

Out of scope for MVP:

- Multi-user or team collaboration.
- Automatic payment, form submission, or irreversible external actions.
- Automatic sending of messages or emails without confirmation.
- Complex personal knowledge base and vector memory.
- Large plugin marketplace.
- Full mobile app.

Default behavior:

- Low-risk internal actions can be saved directly.
- Batch task creation requires plan confirmation.
- External or sensitive actions require explicit execution confirmation.

## Target Experience

Example request:

```text
帮我周五前搞定签证材料
```

Expected assistant behavior:

1. Identify the goal, deadline, and likely missing information.
2. Draft a task plan.
3. Ask the user to confirm before creating multiple tasks and reminders.
4. Save confirmed goals, tasks, and reminders.
5. Show them in the dashboard.
6. Remind the user at useful times.
7. Include the goal in daily summaries until it is completed or cancelled.

## Architecture

Use a single Python backend with multiple entry points.

```mermaid
flowchart LR
  Chat["Chat Entry<br/>Telegram/WeChat/Feishu later"] --> API["FastAPI Backend"]
  Web["Web Dashboard"] --> API
  API --> Workflow["Agent Workflow<br/>intent/extract/clarify/plan/confirm"]
  Workflow --> TaskStore["Task Store"]
  Workflow --> MemoryStore["Memory Store"]
  Workflow --> ToolRuntime["Tool Runtime"]
  Scheduler["APScheduler<br/>reminders/daily summaries"] --> API
  API --> DB["Postgres<br/>SQLite in development"]
```

Core components:

- `api`: HTTP and future WebSocket endpoints.
- `agent`: workflow state, nodes, transitions, and prompt orchestration.
- `tasks`: goal, task, reminder business logic.
- `memory`: structured personal preferences and rules.
- `tools`: search, draft generation, calendar/reminder integration.
- `scheduler`: reminders, daily summaries, and recurring jobs.
- `db`: models, sessions, migrations.
- `llm`: LLM client wrapper and prompt templates.

## Technology Stack

Recommended MVP stack:

- Frontend: Next.js, React, Tailwind, shadcn/ui.
- Backend: FastAPI.
- ORM and models: SQLModel.
- Database: SQLite for local development, Postgres for deployment.
- Scheduler: APScheduler for MVP.
- Queue: none initially; add Redis + RQ or Celery when background work grows.
- Agent workflow: custom lightweight state machine.
- Future workflow option: LangGraph.
- LLM layer: OpenAI API wrapped behind an internal service.
- Deployment: Docker Compose for local and VPS-style deployment; later Fly.io, Render, or similar.

The MVP should not depend on LangGraph directly, but the workflow must be LangGraph-compatible from day one.

Keep the frontend/backend boundary explicit:

- Next.js owns pages, routing, UI components, client-side state, and the in-dashboard chat interface.
- FastAPI owns agent workflow, tasks, memory, scheduling, tools, database writes, and all business rules.
- Do not implement duplicate business logic in Next.js API Routes.

## LangGraph-Compatible Workflow Design

Avoid a monolithic `handle_message()` function. Model the workflow as explicit state, nodes, and transitions.

Example state shape:

```python
class AgentState(BaseModel):
    conversation_id: str
    user_input: str
    intent: str | None = None
    extracted: dict = {}
    missing_fields: list[str] = []
    draft_plan: dict | None = None
    pending_confirmation: bool = False
    tool_calls: list[dict] = []
```

Each workflow step should be a focused function:

```python
async def classify_intent(state: AgentState) -> AgentState: ...
async def extract_entities(state: AgentState) -> AgentState: ...
async def check_missing_info(state: AgentState) -> AgentState: ...
async def draft_plan(state: AgentState) -> AgentState: ...
async def apply_confirmed_plan(state: AgentState) -> AgentState: ...
```

Routing should be explicit:

```python
def route_after_missing_info(state: AgentState) -> str:
    if state.missing_fields:
        return "ask_clarification"
    return "draft_plan"
```

Expose workflow implementations through a stable protocol:

```python
class AgentWorkflow(Protocol):
    async def run(self, state: AgentState) -> AgentState: ...
    async def resume(self, state: AgentState, event: UserEvent) -> AgentState: ...
```

Initial implementation:

```python
class SimpleAgentWorkflow:
    ...
```

Future implementation:

```python
class LangGraphAgentWorkflow:
    ...
```

The API layer should depend only on `AgentWorkflow`, not on the concrete workflow engine.

## Core Data Model

### Goal

Represents a larger user objective.

Fields:

- `id`
- `title`
- `description`
- `status`: `active`, `paused`, `completed`, `cancelled`
- `priority`
- `deadline`
- `created_at`
- `updated_at`

### Task

Represents an actionable step.

Fields:

- `id`
- `goal_id`
- `title`
- `description`
- `status`: `todo`, `doing`, `blocked`, `done`, `cancelled`
- `priority`
- `due_at`
- `estimated_minutes`
- `source`: `chat`, `web`, `scheduler`, `tool`
- `created_at`
- `updated_at`

### Reminder

Represents a scheduled notification.

Fields:

- `id`
- `task_id`
- `goal_id`
- `message`
- `remind_at`
- `channel`: `chat`, `web`, `email`
- `status`: `pending`, `sent`, `dismissed`
- `created_at`

### Memory

Represents structured personal memory. Use key-value records for MVP instead of vector memory.

Fields:

- `id`
- `key`
- `value`
- `category`: `preference`, `profile`, `rule`, `project`
- `confidence`
- `created_at`
- `updated_at`

Examples:

```text
timezone = "Asia/Shanghai"
work_hours = "10:00-18:30"
summary_style = "short_actionable"
auto_execute_external_actions = false
```

### Conversation

Represents a chat or web interaction thread.

Fields:

- `id`
- `channel`
- `external_thread_id`
- `status`: `open`, `resolved`
- `created_at`
- `updated_at`

### Message

Represents a user, assistant, system, or tool message.

Fields:

- `id`
- `conversation_id`
- `role`: `user`, `assistant`, `system`, `tool`
- `content`
- `created_at`

### ToolCall

Represents an auditable tool execution.

Fields:

- `id`
- `conversation_id`
- `tool_name`
- `input`
- `output_summary`
- `status`: `pending`, `success`, `failed`, `requires_confirmation`
- `created_at`

## Agent Workflow

Primary state flow:

```mermaid
stateDiagram-v2
  [*] --> ReceiveInput
  ReceiveInput --> ClassifyIntent
  ClassifyIntent --> ExtractEntities
  ExtractEntities --> CheckMissingInfo
  CheckMissingInfo --> AskClarification: missing info
  CheckMissingInfo --> DraftPlan: enough info
  AskClarification --> ReceiveInput
  DraftPlan --> NeedConfirmation
  NeedConfirmation --> ApplyChanges: user confirms
  NeedConfirmation --> RevisePlan: user edits
  RevisePlan --> NeedConfirmation
  ApplyChanges --> ScheduleFollowup
  ScheduleFollowup --> Respond
  Respond --> [*]
```

Supported MVP intents:

- `create_goal`
- `create_task`
- `create_reminder`
- `summarize_content`
- `draft_content`
- `search_information`
- `update_task_status`
- `daily_review`
- `unknown`

Clarify when:

- The user implies urgency or a deadline but gives no concrete time.
- Required execution details are missing.
- The request depends on external information.
- The action is sensitive or externally visible.
- The generated plan would create multiple tasks or reminders with uncertain assumptions.

Do not clarify when:

- The request is a simple, low-risk reminder with a clear time.
- The user asks only for a draft or summary.
- A low-risk task can be created now and refined later.

## Confirmation Levels

Level 0: no confirmation required.

- Save a normal note.
- Create a simple task.
- Generate a draft.

Level 1: plan confirmation required.

- Decompose a goal into multiple tasks.
- Create multiple reminders.
- Make a schedule with assumptions.

Level 2: execution confirmation required.

- Send an email or message.
- Change a calendar event.
- Submit a form.
- Call an external service with side effects.

The MVP should support Level 0 and Level 1. Level 2 should be represented in the model and tool status, but actual external execution can wait until a later version.

## Tool Runtime

Tools must have structured input and output schemas. Every tool call must be recorded in `ToolCall`.

MVP tools:

1. Web search.
2. Draft generation.
3. Local reminder or calendar reminder.

Tool behavior rules:

- Return a structured result plus a short human-readable summary.
- Mark failures explicitly.
- Never report success unless the tool completed.
- For sensitive actions, return `requires_confirmation`.

## Web Dashboard

MVP dashboard views:

- Today: tasks due today, overdue tasks, active reminders.
- Week: active goals and upcoming deadlines.
- Task detail: status, due date, linked reminders, source conversation.
- Memory: editable preferences and rules.
- Activity: recent tool calls and assistant actions.

The dashboard is not a marketing site. It is an operational surface for reviewing and correcting the assistant's state.

## Scheduler

APScheduler handles:

- Reminder delivery.
- Daily summary generation.
- Weekly review generation later.
- Periodic cleanup of stale conversations.

Scheduler jobs should call internal application services or API handlers rather than duplicating agent logic.

## MVP Milestones

### V0: Personal Task Assistant

- FastAPI backend.
- Database models for goals, tasks, reminders, conversations, messages, memories, and tool calls.
- Chat-like API endpoint.
- In-dashboard chat interface.
- Chat adapter interface for future Telegram, WeChat, or Feishu integration.
- Manual web dashboard.
- Simple reminder scheduler.

### V1: Planning Assistant

- Intent classification.
- Entity extraction.
- Clarifying questions.
- Goal decomposition.
- Plan confirmation.
- Daily summary.

### V2: Light Execution Assistant

- Web search tool.
- Draft generation tool.
- Calendar or local reminder integration.
- Tool call audit trail.

### V3: Personal Memory Assistant

- Structured preference management.
- Project memory.
- Reuse of past task patterns.
- Weekly review.

### V4: Advanced Automation

- LangGraph migration if workflow complexity warrants it.
- Multi-step tool workflows.
- Confirmed external execution.
- Optional vector search for personal knowledge.

## Success Criteria

The MVP is successful if:

- The user uses it every day for one week.
- The user creates or progresses at least three tasks per day.
- Daily summaries are short, useful, and not noisy.
- Reminders are timely and easy to dismiss or adjust.
- Every external or tool-based action is auditable.
- The workflow code can be migrated to LangGraph without rewriting API handlers, database models, or tool schemas.

## Risks

Main risks:

- The assistant becomes too broad and stops being reliable.
- Workflow logic leaks into API handlers.
- Task state is inferred from chat history instead of structured records.
- Tool calls lack schemas and become hard to reuse.
- The product becomes a workflow platform instead of a daily assistant.

Mitigations:

- Keep MVP focused on task and reminder loops.
- Use explicit `AgentState`, node functions, and routing functions.
- Treat the database as the source of truth for tasks and reminders.
- Record all tool calls.
- Add tools slowly and require confirmation for sensitive actions.
