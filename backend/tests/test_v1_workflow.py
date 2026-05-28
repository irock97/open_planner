from sqlmodel import Session, select

from app.agent.schemas import AgentState, UserEvent
from app.agent.v1_nodes import gather_context, plan_steps, respond, understand_request
from app.agent.v1_workflow import V1AgentWorkflow
from app.db.models import HumanRequest, Task, ToolCall
from app.llm.fake import FakeLLMProvider
from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse
from app.policy.guard import PolicyGuard
from app.search.mock import MockSearchProvider
from app.search.schemas import SearchResult
from app.tools.executor import ToolExecutor


def test_understand_request_returns_patch_from_mock_llm():
    llm = FakeLLMProvider(
        parsed={
            "user_goal": "交房租",
            "request_kind": "task",
            "required_capabilities": ["tasks"],
            "missing_information": [],
            "needs_search": False,
            "needs_internal_action": True,
            "confidence": 0.9,
        }
    )
    state = AgentState(conversation_id="c1", user_input="提醒我交房租")

    patch = understand_request(state, llm)

    assert patch["understanding"]["user_goal"] == "交房租"
    assert patch["understanding"]["needs_internal_action"] is True
    assert llm.requests[0].purpose == "understand_request"


def test_understand_request_uses_strict_response_schema():
    llm = FakeLLMProvider(
        parsed={
            "user_goal": "交房租",
            "request_kind": "task",
            "needs_internal_action": True,
        }
    )
    state = AgentState(conversation_id="c1", user_input="提醒我交房租")

    understand_request(state, llm)

    schema = llm.requests[0].response_schema
    assert schema is not None
    _assert_strict_objects(schema)
    assert set(schema["required"]) == set(schema["properties"])


def test_plan_steps_returns_planned_tool_calls():
    llm = FakeLLMProvider(
        parsed={
            "planned_tool_calls": [
                {
                    "tool_name": "task_tool",
                    "action_name": "create_task",
                    "payload": {"title": "交房租"},
                    "risk_level": "low_write",
                    "reason": "user asked to create one task",
                }
            ]
        }
    )
    state = AgentState(
        conversation_id="c1",
        user_input="提醒我交房租",
        understanding={
            "user_goal": "交房租",
            "request_kind": "task",
            "needs_internal_action": True,
        },
    )

    patch = plan_steps(state, llm)

    assert patch["planned_tool_calls"][0]["tool_name"] == "task_tool"
    assert patch["planned_tool_calls"][0]["payload"] == {"title": "交房租"}
    assert llm.requests[0].purpose == "plan_steps"


def test_plan_steps_uses_strict_response_schema_with_payload_fields():
    llm = FakeLLMProvider(parsed={"planned_tool_calls": []})
    state = AgentState(conversation_id="c1", user_input="提醒我交房租")

    plan_steps(state, llm)

    schema = llm.requests[0].response_schema
    assert schema is not None
    _assert_strict_objects(schema)
    payload_schema = schema["properties"]["planned_tool_calls"]["items"]["properties"]["payload"]
    assert "title" in payload_schema["properties"]
    assert payload_schema["additionalProperties"] is False


def test_node_functions_do_not_mutate_original_state():
    llm = FakeLLMProvider(
        parsed={
            "user_goal": "交房租",
            "request_kind": "task",
            "needs_internal_action": True,
        }
    )
    state = AgentState(conversation_id="c1", user_input="提醒我交房租")

    patch = understand_request(state, llm)

    assert state.understanding is None
    assert patch["understanding"] is not state.understanding


def test_gather_context_adds_search_results_without_mutating_state():
    search_provider = MockSearchProvider(
        results=[
            SearchResult(
                title="Tavily",
                url="https://example.com",
                snippet="Search result",
            )
        ]
    )
    state = AgentState(
        conversation_id="c1",
        user_input="查一下 Tavily",
        understanding={"user_goal": "Tavily", "needs_search": True},
        context={"existing": "value"},
    )

    patch = gather_context(state, search_provider)

    assert patch["context"]["existing"] == "value"
    assert patch["context"]["search"]["results"][0]["title"] == "Tavily"
    assert "search" not in state.context


def test_respond_returns_message_blocks():
    state = AgentState(conversation_id="c1", user_input="hello", response="已处理")

    patch = respond(state)

    assert patch["message_blocks"] == [{"type": "text", "content": {"text": "已处理"}}]


def test_respond_preserves_existing_message_blocks():
    state = AgentState(
        conversation_id="c1",
        user_input="hello",
        message_blocks=[{"type": "human_request", "content": {"kind": "confirm"}}],
    )

    patch = respond(state)

    assert patch["message_blocks"] == [{"type": "human_request", "content": {"kind": "confirm"}}]


def test_v1_workflow_executes_low_risk_task(session: Session):
    workflow = _workflow(
        session,
        _SequencedLLM(
            [
                LLMResponse(
                    text="",
                    parsed={
                        "user_goal": "交房租",
                        "request_kind": "task",
                        "needs_internal_action": True,
                    },
                ),
                LLMResponse(
                    text="",
                    parsed={
                        "planned_tool_calls": [
                            {
                                "tool_name": "task_tool",
                                "action_name": "create_task",
                                "payload": {"title": "交房租"},
                                "risk_level": "low_write",
                                "reason": "single task",
                            }
                        ]
                    },
                ),
                LLMResponse(text="已创建任务：交房租"),
            ]
        ),
    )

    result = workflow.run(AgentState(conversation_id="c1", user_input="提醒我交房租"))

    tasks = session.exec(select(Task)).all()
    assert tasks[0].title == "交房租"
    assert result.changed_resources == ["tasks"]
    assert result.tool_calls[0]["result"]["status"] == "success"
    assert result.response == "已创建任务：交房租"


def test_v1_workflow_creates_human_request_for_goal_plan(session: Session):
    workflow = _workflow(
        session,
        _SequencedLLM(
            [
                LLMResponse(
                    text="",
                    parsed={
                        "user_goal": "准备签证材料",
                        "request_kind": "goal",
                        "needs_internal_action": True,
                    },
                ),
                LLMResponse(
                    text="",
                    parsed={
                        "planned_tool_calls": [
                            {
                                "tool_name": "goal_tool",
                                "action_name": "create_goal",
                                "payload": {"title": "准备签证材料"},
                                "risk_level": "confirm_required",
                                "reason": "multi-step goal",
                            }
                        ]
                    },
                ),
            ]
        ),
    )

    result = workflow.run(AgentState(conversation_id="c1", user_input="帮我准备签证材料"))

    requests = session.exec(select(HumanRequest)).all()
    tool_calls = session.exec(select(ToolCall)).all()
    assert requests[0].kind == "confirm"
    assert result.human_request_id == requests[0].id
    assert result.pending_confirmation is True
    assert result.message_blocks[0]["type"] == "human_request"
    assert tool_calls[0].human_request_id == requests[0].id


def test_v1_workflow_rejects_file_tool(session: Session):
    workflow = _workflow(
        session,
        _SequencedLLM(
            [
                LLMResponse(
                    text="",
                    parsed={
                        "user_goal": "修改文件",
                        "request_kind": "file_edit",
                        "needs_internal_action": True,
                    },
                ),
                LLMResponse(
                    text="",
                    parsed={
                        "planned_tool_calls": [
                            {
                                "tool_name": "file_tool",
                                "action_name": "edit_file",
                                "payload": {"path": "a.txt"},
                                "risk_level": "unsupported_or_external",
                                "reason": "requires file access",
                            }
                        ]
                    },
                ),
                LLMResponse(text="当前不支持直接修改文件。"),
            ]
        ),
    )

    result = workflow.run(AgentState(conversation_id="c1", user_input="帮我修改 a.txt"))

    tool_calls = session.exec(select(ToolCall)).all()
    assert tool_calls[0].status == "rejected"
    assert result.tool_calls[0]["result"]["status"] == "rejected"
    assert result.response == "当前不支持直接修改文件。"


def test_v1_workflow_stops_current_turn_on_confirm_request(session: Session):
    workflow = _workflow(
        session,
        _SequencedLLM(
            [
                LLMResponse(
                    text="",
                    parsed={
                        "user_goal": "记住偏好并创建任务",
                        "request_kind": "mixed",
                        "needs_internal_action": True,
                    },
                ),
                LLMResponse(
                    text="",
                    parsed={
                        "planned_tool_calls": [
                            {
                                "tool_name": "memory_tool",
                                "action_name": "save_memory",
                                "payload": {
                                    "key": "work_style",
                                    "value": "morning",
                                    "category": "preference",
                                },
                                "risk_level": "low_write",
                                "reason": "remember preference",
                            },
                            {
                                "tool_name": "task_tool",
                                "action_name": "create_task",
                                "payload": {"title": "交房租"},
                                "risk_level": "low_write",
                                "reason": "single task",
                            },
                        ]
                    },
                ),
            ]
        ),
    )

    result = workflow.run(
        AgentState(conversation_id="c1", user_input="记住我早上效率高并提醒交房租")
    )

    assert result.pending_confirmation is True
    assert result.human_request_id is not None
    assert session.exec(select(Task)).all() == []


def test_v1_workflow_creates_clarify_request_for_missing_information(session: Session):
    workflow = _workflow(
        session,
        _SequencedLLM(
            [
                LLMResponse(
                    text="",
                    parsed={
                        "user_goal": "创建任务",
                        "request_kind": "task",
                        "needs_internal_action": True,
                    },
                ),
                LLMResponse(
                    text="",
                    parsed={
                        "planned_tool_calls": [
                            {
                                "tool_name": "task_tool",
                                "action_name": "create_task",
                                "payload": {},
                                "risk_level": "low_write",
                                "reason": "missing title",
                            }
                        ]
                    },
                ),
            ]
        ),
    )

    result = workflow.run(AgentState(conversation_id="c1", user_input="帮我创建一个任务"))

    request = session.exec(select(HumanRequest)).one()
    assert request.kind == "clarify"
    assert request.options == []
    assert result.message_blocks[0]["content"]["kind"] == "clarify"


def test_v1_workflow_resume_is_explicitly_not_supported(session: Session):
    workflow = _workflow(session, _SequencedLLM([]))
    state = AgentState(conversation_id="c1", user_input="确认")
    event = UserEvent(type="confirm", text="确认")

    try:
        workflow.resume(state, event)
    except NotImplementedError as exc:
        assert "persisted human requests" in str(exc)
    else:
        raise AssertionError("resume should route through human request APIs")


def _assert_strict_objects(schema):
    if isinstance(schema, dict):
        if schema.get("type") == "object" or "properties" in schema:
            assert schema.get("additionalProperties") is False
            assert set(schema.get("required", [])) == set(schema.get("properties", {}))
            assert "default" not in schema
        for value in schema.values():
            _assert_strict_objects(value)
    elif isinstance(schema, list):
        for item in schema:
            _assert_strict_objects(item)


def _workflow(session: Session, llm) -> V1AgentWorkflow:
    return V1AgentWorkflow(
        session=session,
        llm=llm,
        tool_executor=ToolExecutor(session=session, policy_guard=PolicyGuard()),
    )


class _SequencedLLM:
    name = "sequenced"
    capabilities = LLMCapabilities(supports_structured_output=True, supports_json_mode=True)

    def __init__(self, responses: list[LLMResponse]):
        self.responses = responses
        self.requests: list[LLMRequest] = []

    def generate(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        return self.responses.pop(0)
