from app.agent.schemas import AgentState
from app.agent.v1_nodes import gather_context, plan_steps, respond, understand_request
from app.llm.fake import FakeLLMProvider
from app.search.mock import MockSearchProvider
from app.search.schemas import SearchResult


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
