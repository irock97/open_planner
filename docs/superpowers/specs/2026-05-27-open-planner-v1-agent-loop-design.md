# Open Planner V1 Agent Loop Design

## Summary

V1 upgrades Open Planner from a rule-based task entry assistant into a general personal daily assistant. The core design follows a Claude Code style agent loop: understand the user's goal, plan the steps, request tool calls, observe results, verify progress, and respond clearly.

V1 is not an intent classifier that maps every request to `create_task` or `create_reminder`. Tasks, reminders, memory, and search are tools the agent can use to complete a broader user goal.

Chosen V1 scope:

- General conversation, advice, planning, and question answering.
- Internal actions for tasks, goals, reminders, and memory.
- Web search through Tavily.
- Multi-provider LLM abstraction supporting OpenAI, Anthropic, and OpenAI-compatible providers such as DeepSeek.
- Human-in-the-loop clarification, confirmation, and choice.
- Policy-enforced tool execution with risk levels.
- LangGraph-compatible node structure, without introducing LangGraph in V1.

Out of scope for V1:

- Multi-user accounts and permission boundaries.
- Calendar, email, file system, notes app, payment, and form-submission side effects.
- Automatic long-term memory writes.
- LangGraph migration.
- Vector knowledge base.
- Streaming responses.
- Rich task editing, drag-and-drop scheduling, and complex calendar UI.

## Product Boundary

Open Planner V1 should feel like a personal operating surface for everyday decisions and commitments. The assistant should handle broad user requests, but only execute actions that are inside its current tool boundary.

Supported behavior:

- Answer ordinary questions when no tool is needed.
- Give recommendations or plans.
- Search the web when the question depends on current or external information.
- Create, query, update, and complete tasks when safe.
- Create and query goals.
- Create reminders when information is clear enough.
- Read memory records and propose memory writes.
- Ask clarifying questions when required information is missing.
- Ask for confirmation before medium-risk actions.
- Explain unsupported capabilities instead of pretending to execute them.

Example request handling:

```text
我下周去日本，帮我准备一下
```

Expected V1 behavior:

1. Understand that the user wants a travel preparation plan.
2. Decide that web search may be useful for current travel requirements.
3. Search with Tavily.
4. Draft a preparation plan with tasks and possible reminders.
5. Ask for confirmation before creating multiple tasks and reminders.
6. Persist confirmed internal actions.
7. Return a concise summary with sources and next steps.

Unsupported request example:

```text
帮我修改这个文件
```

Expected V1 behavior:

1. Understand that this requires file-system or file-editing capability.
2. Recognize that V1 does not implement `file_tool`.
3. Explain that Open Planner V1 cannot directly modify local files.
4. Offer to help draft the modification plan or edited text if the user pastes the content.

## Architecture

FastAPI remains the only backend business boundary. Next.js owns UI rendering and user interaction, but it must not duplicate agent, task, memory, search, or policy logic.

```mermaid
flowchart LR
  UI["Next.js Dashboard"] --> API["FastAPI API"]
  API --> Agent["Agent Loop"]
  Agent --> LLM["LLMProvider"]
  Agent --> Search["SearchProvider"]
  Agent --> Policy["PolicyGuard"]
  Policy --> Executor["ToolExecutor"]
  Executor --> Tools["Task / Goal / Reminder / Memory / Search / Human Tools"]
  Tools --> DB["SQLModel + SQLite"]
  Agent --> DB
```

Backend modules:

- `backend/app/llm/`
  - Defines the provider interface and normalized request/response schemas.
  - Implements `OpenAIProvider`, `AnthropicProvider`, and `OpenAICompatibleProvider`.
  - Exposes capabilities instead of provider-specific branching to upper layers.

- `backend/app/search/`
  - Defines `SearchProvider`.
  - Implements `TavilySearchProvider`.
  - Provides `MockSearchProvider` for tests.

- `backend/app/agent/`
  - Keeps `AgentState` and `AgentWorkflow`.
  - Adds V1 node functions and `V1AgentWorkflow`.
  - Organizes logic as LangGraph-compatible nodes and routers without adding LangGraph.

- `backend/app/tools/`
  - Defines tool request and result schemas.
  - Implements tool adapters for tasks, goals, reminders, memory, search, and human requests.

- `backend/app/policy/`
  - Implements `PolicyGuard`.
  - Decides whether a planned tool call is allowed, requires clarification, requires confirmation, requires choice, or is unsupported.

- `backend/app/actions/`
  - Optional service boundary for executable internal action descriptions if the implementation plan finds it useful.
  - The core invariant is that workflow planning and business writes stay separate.

- `backend/app/memory/`
  - Adds a real memory service for reading, proposing, and saving confirmed memory records.

- `backend/app/tasks/`
  - Extends current task service with query, update, complete, goal, and reminder operations needed by tools.

Frontend modules:

- `frontend/components/ChatPanel.tsx`
  - Displays structured assistant message blocks.
  - Shows human request cards for clarify, confirm, and choose.

- `frontend/lib/api.ts`
  - Calls FastAPI only.
  - Adds endpoints for answering human requests and restoring pending requests.

- Existing dashboard pages stay operational and refresh changed resources after chat actions.

## Agent Loop

V1 uses this loop:

```text
Understand -> Plan -> Act -> Observe -> Verify/Respond
```

The implementation should be split into explicit node functions:

1. `load_conversation`
   - Get or create the conversation.
   - Save the user message.
   - Load recent conversation messages.

2. `understand_request`
   - Calls the LLM to produce a structured understanding of the user goal.
   - Does not reduce every request to an internal action.
   - Identifies required capabilities such as `tasks`, `reminders`, `memory`, `search`, `file_system`, `external_accounts`, or `general_reasoning`.

3. `gather_context`
   - Reads internal task, goal, reminder, and memory context when needed.
   - Calls Tavily through `SearchProvider` when `search` is needed.
   - Stores search results and internal context in `AgentState`.

4. `plan_steps`
   - Calls the LLM to create a structured plan.
   - The plan contains zero or more `PlannedToolCall` records.
   - The LLM may request `human_tool`, but this is not trusted as the only confirmation mechanism.

5. `apply_policy_and_execute`
   - Passes each `PlannedToolCall` through `PolicyGuard`.
   - Executes automatically allowed calls.
   - Creates `HumanRequest` records for clarification, confirmation, or choice.
   - Rejects unsupported tool calls.

6. `observe_results`
   - Adds tool results, human request IDs, search results, and failures to state.
   - Stops dependent execution if a required tool failed.

7. `respond`
   - Produces structured message blocks for the frontend.
   - Clearly states what was done, what needs confirmation, what failed, or what is unsupported.

Node functions should be migration-friendly. They should accept state plus injected dependencies and return a state patch instead of mutating `AgentState` in place.

```python
# Avoid this shape because it hides side effects.
def plan_steps(state: AgentState) -> None:
    state.plan = ...

# Prefer this shape because it maps cleanly to LangGraph state updates.
def plan_steps(state: AgentState) -> dict:
    return {"plan": ...}
```

The workflow orchestrator is responsible for merging patches into the current state and deciding the next node. This keeps routing decisions centralized and makes future LangGraph migration mostly a wiring change.

The API layer should depend on `AgentWorkflow`, not a concrete implementation. A future LangGraph migration should be able to replace the workflow orchestrator while reusing node functions, providers, tools, policy, and persistence.

### Agent Loop Routing Decisions

The loop is not strictly linear after policy evaluation. The implementation must follow this decision table so API behavior, frontend behavior, and tests stay aligned.

| Condition | Behavior | Next node |
| --- | --- | --- |
| All planned tool calls are auto-allowed and execute successfully | Execute all allowed calls and collect results | `observe_results` |
| At least one tool call requires `confirm`, `clarify`, or `choose` | Create one `HumanRequest`, skip execution of the gated call, and stop the current turn | `respond` with `human_request` |
| A planned tool call requires an unsupported or external capability | Record a rejected tool call, continue with other allowed independent calls | `observe_results` |
| A tool execution fails | Mark that tool call failed, stop dependent steps, continue independent steps when safe | `observe_results` |
| LLM output cannot be validated after one repair attempt | Do not execute tools; return an error block | `respond` |

Only independent calls may continue after an unsupported or failed call. If the remaining call depends on the failed or rejected result, it must be skipped and represented in the response as blocked.

## Request Understanding Schema

V1 should use a structured understanding object rather than a narrow intent enum.

```python
class RequestUnderstanding(BaseModel):
    user_goal: str
    request_kind: Literal[
        "question",
        "advice",
        "planning",
        "internal_action",
        "search",
        "file_work",
        "external_action",
        "small_talk",
        "unsupported",
    ]
    required_capabilities: list[str]
    missing_information: list[str]
    needs_search: bool
    needs_internal_action: bool
    confidence: float
    unsupported_reason: str | None = None
```

Examples:

- "我今天该先做什么？"
  - `request_kind`: `advice`
  - `required_capabilities`: `["tasks", "goals", "general_reasoning"]`

- "最近 DeepSeek API 怎么接？"
  - `request_kind`: `search`
  - `required_capabilities`: `["search", "general_reasoning"]`

- "帮我修改这个文件"
  - `request_kind`: `file_work`
  - `required_capabilities`: `["file_system", "text_editing"]`
  - Unsupported in V1.

## LLM Provider Abstraction

The agent workflow must not know which model provider is active. Upper layers only depend on `LLMProvider` and `LLMResponse`.

```python
class LLMProvider(Protocol):
    name: str
    capabilities: LLMCapabilities

    def generate(self, request: LLMRequest) -> LLMResponse:
        ...
```

```python
class LLMRequest(BaseModel):
    purpose: Literal["understand_request", "plan_steps", "respond", "repair_json"]
    messages: list[LLMMessage]
    response_schema: dict | None = None
    temperature: float = 0.2
    max_tokens: int | None = None
```

```python
class LLMResponse(BaseModel):
    text: str
    parsed: dict | None = None
    raw: dict
    usage: LLMUsage | None = None
    finish_reason: str | None = None
```

```python
class LLMCapabilities(BaseModel):
    supports_structured_output: bool
    supports_json_mode: bool
    supports_tool_calling: bool
    supports_streaming: bool
```

Rules:

- Agent workflow must not branch on provider name.
- Agent workflow may branch on provider capabilities.
- Providers normalize vendor-specific request formats, response formats, usage data, and errors.
- Structured output must pass Pydantic validation before execution.
- If strict structured output is not available, the provider should use JSON instructions plus validation.
- If validation fails, the workflow may attempt one JSON repair call.
- If repair fails, the workflow returns a clear error and performs no write.

V1 providers:

- `OpenAIProvider`
- `AnthropicProvider`
- `OpenAICompatibleProvider`
  - Used for DeepSeek and other OpenAI-compatible APIs.
  - Configured through base URL, API key, and model name.

## Search Provider

Web search is independent from the LLM provider. This prevents the system from depending on a single model vendor's built-in search feature.

```python
class SearchProvider(Protocol):
    name: str

    def search(self, request: SearchRequest) -> SearchResponse:
        ...
```

```python
class SearchRequest(BaseModel):
    query: str
    max_results: int = 5
    topic: str | None = None
    recency_days: int | None = None
```

```python
class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
```

```python
class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    published_at: datetime | None = None
    source: str | None = None
```

V1 implementation:

- `TavilySearchProvider` for real search.
- `MockSearchProvider` for deterministic tests.

Rules:

- Search requests are recorded as tool calls.
- Search results are passed to the LLM as context.
- Responses using search should expose source links in message blocks.
- If search is required and fails, the assistant must say it could not complete the search.
- If search is optional and fails, the assistant may continue with available context while stating that live search was unavailable.

## Tools

Tools are the agent's capabilities. They are not intent classes.

Implemented V1 tools:

- `task_tool`
  - Create, query, update, and complete tasks.

- `goal_tool`
  - Create and query goals.
  - Draft goal decomposition into tasks.

- `reminder_tool`
  - Create and query reminders.

- `memory_tool`
  - Read memory.
  - Propose memory.
  - Save memory only after confirmation.

- `search_tool`
  - Calls `SearchProvider`.

- `human_tool`
  - Creates clarification, confirmation, and choice requests.

- `response_tool`
  - Formats final assistant message blocks.

Reserved but not implemented in V1:

- `file_tool`
- `calendar_tool`
- `email_tool`
- `notes_tool`

The agent may identify that a reserved tool is needed, but V1 must not execute it.

## Planned Tool Calls

The LLM outputs requested tool calls, not direct side effects.

```python
class PlannedToolCall(BaseModel):
    tool_name: str
    action_name: str
    payload: dict
    risk_level: Literal["read", "low_write", "confirm_required", "unsupported_or_external"]
    reason: str
```

The system must validate planned calls before execution:

- Tool name must exist or be recognized as reserved.
- Action name must be allowed for that tool.
- Payload must pass the tool action schema.
- Risk level is advisory from the LLM, not authoritative.
- `PolicyGuard` computes the authoritative policy decision.

## PolicyGuard

Confirmation is a backend safety policy, not a model behavior. The model may request `human_tool.confirm`, but it cannot bypass confirmation by omitting it.

Execution chain:

```text
LLM -> PlannedToolCall -> PolicyGuard -> ToolExecutor or HumanTool or UnsupportedResponse
```

Policy levels:

### `read`

Read-only and no side effects.

Examples:

- Query tasks.
- Query goals.
- Query reminders.
- Read memory.
- Search the web.
- Generate draft text.

Default decision: auto-allow.

### `low_write`

Low-risk single-record write.

Examples:

- Create one simple task.
- Create one clear reminder with time and message.
- Complete one uniquely matched task.

Auto-allow only when:

- Payload is complete.
- Exactly one record is affected.
- The operation has no external account side effect.
- The operation does not write long-term memory.
- The target is unambiguous.

Otherwise the decision becomes `clarify`, `choose`, or `confirm`.

### `confirm_required`

Medium-risk, batch, or long-term action.

Examples:

- Create a goal with multiple tasks.
- Create multiple reminders.
- Bulk update tasks.
- Save long-term memory.
- Create plan items from search results.
- Change important existing fields such as due time, priority, or goal assignment.

Default decision: create `HumanRequest(kind="confirm")`.

### `unsupported_or_external`

V1 does not execute these actions.

Examples:

- Send email.
- Modify calendar.
- Modify local files.
- Write to external notes apps.
- Make payments.
- Submit forms.
- Delete large amounts of data.

Default decision: return an unsupported response or draft-only alternative.

## Human-in-the-loop

Human-in-the-loop is represented as `human_tool`, but it is also enforced by `PolicyGuard`.

Human request kinds:

- `clarify`
  - Ask for missing information.

- `confirm`
  - Ask for approval before execution.

- `choose`
  - Ask the user to select among multiple candidates.

Persistent model:

```python
class HumanRequest(SQLModel, table=True):
    id: str
    conversation_id: str
    kind: str
    prompt: str
    options: list[dict]
    status: str
    response: dict | None
    created_at: datetime
    updated_at: datetime
```

Allowed statuses:

- `pending`
- `answered`
- `cancelled`
- `expired`

Rules:

- A pending human request must survive page refresh.
- Answering a human request resumes the agent loop.
- Confirming the same request twice must not execute actions twice.
- Confirmation text must show concrete actions and affected resources.

Frontend recovery flow:

1. On page load or refresh, the frontend calls `GET /api/human-requests/pending`.
2. If a pending request exists, the frontend renders the matching clarify, confirm, or choose card.
3. The frontend does not need to reconstruct the full conversation history to recover the interaction.
4. The user acts directly on the card.
5. The frontend sends the answer to `POST /api/human-requests/{id}/answer`.
6. The backend resumes the agent loop from persisted `HumanRequest`, `Conversation`, `Message`, and related tool records.

Expiration:

- V1 uses a 24-hour TTL for pending human requests.
- Expiration is computed at query or answer time with `updated_at + TTL`.
- V1 does not require a scheduler job just to expire human requests.
- Expired requests return a clear status and cannot execute actions.

## Data Model Changes

V1 reuses these existing models:

- `Goal`
- `Task`
- `Reminder`
- `Memory`
- `Conversation`
- `Message`
- `ToolCall`

V1 adds:

- `HumanRequest`

V1 extends `ToolCall` with:

- `action_name`
- `risk_level`
- `requires_confirmation`
- `policy_decision`
- `error_message`
- `human_request_id`

Existing fields remain useful:

- `conversation_id`
- `tool_name`
- `input`
- `output_summary`
- `status`
- `created_at`

`policy_decision` records the authoritative `PolicyGuard` result, not the LLM's suggested risk. Allowed values are:

- `allow`
- `clarify`
- `choose`
- `confirm`
- `reject`

Audit field conventions:

- `input` stores JSON-serializable structured input.
- `output_summary` stores a human-readable summary truncated to 2000 characters.
- `error_message` stores a concise failure reason suitable for logs and debugging.
- Raw provider responses should not be copied wholesale into `ToolCall`; keep them in provider-local debug logs only when needed.

The database remains SQLite in development. V1 still uses `SQLModel.metadata.create_all()` and does not introduce Alembic. Formal migrations can be added after the model stabilizes.

## API Design

Existing endpoints to keep:

- `GET /health`
- `GET /api/tasks/today`
- `GET /api/tasks/goals`
- `POST /api/tasks/{task_id}/done`

Updated endpoint:

- `POST /api/chat`
  - Accepts user input and optional conversation ID.
  - Runs the V1 agent loop.
  - Returns structured assistant message blocks, pending human request, and changed resources.

New endpoints:

- `POST /api/human-requests/{id}/answer`
  - Answers a clarify, confirm, or choose request.
  - Resumes the agent loop from persisted state.
  - Returns the same response shape as `/api/chat`.

- `GET /api/human-requests/pending`
  - Returns pending requests for the current single-user environment.
  - Used by frontend refresh recovery.

Suggested response shape:

```python
class ChatResponse(BaseModel):
    conversation_id: str
    messages: list[AssistantMessageBlock]  # Only blocks produced by this interaction.
    human_request: HumanRequestResponse | None
    changed_resources: list[Literal["tasks", "goals", "reminders", "memory"]]
```

`messages` is an append-only delta for the current interaction, not the full conversation history. The frontend appends these blocks to its rendered chat transcript. It must not replace the entire transcript with this list, and the backend must not return older blocks in this field.

Suggested message block shape:

```python
class AssistantMessageBlock(BaseModel):
    type: Literal[
        "text",
        "search_results",
        "action_summary",
        "human_request",
        "unsupported",
        "error",
    ]
    content: dict
```

## Frontend Design

The frontend renders structured assistant state and forwards user decisions. It must not reimplement policy.

Allowed frontend responsibilities:

- Page routing and layout.
- Rendering assistant blocks.
- Calling FastAPI endpoints.
- Local chat transcript state.
- Optimistic UI for pending send states.
- Local cache invalidation and resource refresh based on `changed_resources`.

Forbidden frontend responsibilities:

- Deciding whether an action needs confirmation.
- Executing business actions without the backend.
- Reconstructing agent state from rendered text.
- Interpreting LLM output directly.

Chat UI supports these blocks:

- `text`
  - Normal assistant text.

- `search_results`
  - Source links and short result summaries.

- `action_summary`
  - What was executed.

- `human_request`
  - Clarification, confirmation, or choice card.

- `unsupported`
  - Explains unsupported capabilities.

- `error`
  - Shows recoverable failures.

Human request UI:

- Confirm card
  - Shows concrete actions.
  - Buttons: confirm and cancel.

- Choose card
  - Shows candidate list.
  - Lets the user select one.

- Clarify card
  - Shows the missing question.
  - The next response is linked to the request through the answer endpoint.

Resource refresh:

- If `changed_resources` includes `tasks`, reload task lists.
- If it includes `goals`, reload goal lists.
- If it includes `reminders` or `memory`, reload relevant future views when implemented.

V1 frontend does not add:

- Rich text editor.
- Drag-and-drop scheduling.
- Complex calendar view.
- Multi-conversation management.
- Streaming output.

## Configuration

V1 removes the `ASSISTANT_` prefix from backend configuration.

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

Backend settings should use:

```python
SettingsConfigDict(env_file=".env", extra="ignore")
```

Implementation must update:

- `.env.example`
- `docker-compose.yml`
- `backend/app/config.py`
- README files
- tests that patch settings

## Error Handling

V1 must prefer explicit failure over false success.

LLM failure:

- Return a clear model-unavailable block.
- Do not execute tools.
- For transient timeout or rate-limit errors, retry up to 3 times with exponential backoff.

Invalid structured output:

- Attempt one repair call.
- If repair fails, return an error block.
- Do not execute writes.

Search failure:

- If live information is required, say search failed.
- If search was optional, continue only when a useful answer is still possible and state that live search was unavailable.
- For transient timeout or rate-limit errors, retry up to 3 times with exponential backoff.

Tool failure:

- Mark `ToolCall.status="failed"`.
- Save `error_message`.
- Stop dependent steps.
- Tell the user what failed.

Policy decision:

- If information is missing, create a clarify request.
- If confirmation is required, create a confirm request.
- If target is ambiguous, create a choose request.
- If unsupported, return unsupported response.

Human request safety:

- Expired, cancelled, or already answered requests cannot be executed again.
- Duplicate confirm clicks must not duplicate side effects.

## Testing Strategy

Fixture conventions:

- Backend tests use in-memory SQLite with `StaticPool`.
- Workflow tests use scenario-level mock providers with explicit canned responses.
- Search tests use `MockSearchProvider` unless testing the Tavily response mapper.
- Tests should assert persisted `ToolCall`, `policy_decision`, and `HumanRequest` records where relevant.

Provider tests:

- Use fake providers for workflow tests.
- Verify providers normalize responses into `LLMResponse`.
- Verify OpenAI-compatible provider supports DeepSeek-style base URL and model configuration.
- Do not call real OpenAI, Anthropic, DeepSeek, or Tavily in unit tests.

Search tests:

- Use `MockSearchProvider`.
- Verify Tavily provider maps vendor response into `SearchResponse`.
- Verify search failures produce no fabricated facts.

Request understanding tests:

- Fixed mock LLM output for:
  - question
  - advice
  - planning
  - task operation
  - search
  - memory proposal
  - unsupported file work

Policy tests:

- `read` is allowed.
- Valid `low_write` is allowed.
- Incomplete `low_write` becomes clarify.
- Ambiguous `low_write` becomes choose.
- `confirm_required` becomes confirm.
- `unsupported_or_external` is rejected or turned into draft-only response.
- Memory writes always require confirmation.

Tool executor tests:

- Task tool creates, lists, updates, and completes tasks.
- Goal tool drafts or creates goals.
- Reminder tool creates clear reminders.
- Memory tool reads and saves only confirmed memory.
- Human tool creates pending requests.
- All tool calls are audited.

API tests:

- `/api/chat` returns structured blocks.
- `/api/chat` can answer a normal question.
- `/api/chat` can perform a low-risk task write.
- `/api/chat` returns confirm request for goal decomposition.
- `/api/human-requests/{id}/answer` executes confirmed actions once.
- Repeating confirmation does not duplicate records.
- Pending requests can be restored after refresh.

Frontend validation:

- `npm run typecheck`
- `npm run build`
- Manual browser check for:
  - normal answer
  - search answer with sources
  - confirm card
  - choose card
  - clarify card
  - unsupported file request

Backend validation:

- `pytest -v`
- `ruff check .`

## Acceptance Scenarios

### Current information

Input:

```text
今天天气怎么样？
```

Expected:

- Agent decides search is required.
- Tavily search is called.
- Response includes source links.
- No task, reminder, or memory is created.

### Simple reminder

Input:

```text
提醒我明天 10 点交房租
```

Expected:

- Agent creates one clear reminder if payload is complete.
- PolicyGuard allows it as `low_write`.
- Response says what was created.

### Goal decomposition

Input:

```text
帮我周五前准备签证材料
```

Expected:

- Agent drafts a goal and multiple tasks.
- PolicyGuard requires confirmation.
- Frontend shows confirm card.
- Confirming creates records once.

### Memory proposal

Input:

```text
记住我喜欢早上处理重要任务
```

Expected:

- Agent creates a memory save request.
- PolicyGuard requires confirmation.
- Confirming saves memory.

### Unsupported file work

Input:

```text
帮我修改这个文件
```

Expected:

- Agent identifies file-system or file-editing capability.
- V1 returns unsupported response.
- It offers to draft edits if the user provides content.

## LangGraph Migration Strategy

V1 must keep migration cost low by preserving clear node boundaries.

Do now:

- Keep workflow node functions small.
- Make node functions return state patches instead of mutating `AgentState` in place.
- Inject providers, tools, and policy through constructors.
- Keep routing decisions centralized in workflow code.
- Keep API handlers dependent on `AgentWorkflow`.
- Keep providers and tool implementations independent from workflow orchestration.

Do not do now:

- Do not add LangGraph dependency.
- Do not put provider-specific logic into workflow.
- Do not let API handlers call tools directly.
- Do not let tools bypass PolicyGuard.

Future migration shape:

```text
V1AgentWorkflow.run()
  load_conversation()
  understand_request()
  gather_context()
  plan_steps()
  apply_policy_and_execute()
  observe_results()
  respond()
```

becomes:

```text
StateGraph(AgentState)
  node: load_conversation
  node: understand_request
  node: gather_context
  node: plan_steps
  node: apply_policy_and_execute
  node: observe_results
  node: respond
  conditional edges: needs_search, needs_human, tool_failed, done
```

Expected migration impact if V1 is implemented as specified:

- LLM providers unchanged.
- Search providers unchanged.
- Tools unchanged.
- PolicyGuard unchanged.
- Database models unchanged.
- API response shape unchanged.
- Main change limited to adding a LangGraph workflow orchestrator and tests.

## Success Criteria

V1 is successful if:

- The assistant handles non-task questions without forcing them into tasks.
- The assistant can search current information through Tavily and cite sources.
- The assistant can create simple low-risk internal records without friction.
- The assistant requires confirmation for batch changes and memory writes.
- Unsupported capabilities are recognized and explained clearly.
- Tool calls and human requests are auditable.
- Refreshing the page does not lose pending confirmation state.
- The workflow can later migrate to LangGraph without rewriting API, providers, tools, policy, or database models.
