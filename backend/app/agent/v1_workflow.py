from typing import Any

from sqlmodel import Session, select

from app.agent.schemas import AgentState, UserEvent
from app.agent.v1_nodes import gather_context, plan_steps, respond, understand_request
from app.db.models import ToolCall
from app.human.service import create_human_request
from app.llm.provider import LLMProvider
from app.search.provider import SearchProvider
from app.tools.executor import ToolExecutor
from app.tools.schemas import PlannedToolCall, ToolResult


class V1AgentWorkflow:
    def __init__(
        self,
        session: Session,
        llm: LLMProvider,
        tool_executor: ToolExecutor,
        search_provider: SearchProvider | None = None,
    ) -> None:
        self.session = session
        self.llm = llm
        self.tool_executor = tool_executor
        self.search_provider = search_provider

    def run(self, state: AgentState) -> AgentState:
        state = self._merge(state, understand_request(state, self.llm))
        state = self._merge(state, gather_context(state, self.search_provider))
        state = self._merge(state, plan_steps(state, self.llm))
        state = self._execute_planned_calls(state)
        if state.human_request_id is not None:
            return self._merge(state, respond(state))
        state = self._merge(state, respond(state, self.llm))
        return state

    def resume(self, state: AgentState, event: UserEvent) -> AgentState:
        raise NotImplementedError("V1 resumes through persisted human requests")

    def _merge(self, state: AgentState, patch: dict[str, Any]) -> AgentState:
        return state.model_copy(update=patch)

    def _execute_planned_calls(self, state: AgentState) -> AgentState:
        tool_calls = list(state.tool_calls)
        changed_resources = list(state.changed_resources)

        for raw_call in state.planned_tool_calls:
            call = PlannedToolCall.model_validate(raw_call)
            result = self.tool_executor.execute(
                conversation_id=state.conversation_id,
                call=call,
            )
            tool_calls.append({"call": call.model_dump(), "result": result.model_dump()})
            changed_resources = _append_unique(changed_resources, result.changed_resources)

            if result.status == "requires_human":
                persisted_tool_call = self._latest_tool_call(state.conversation_id)
                request = self._create_human_request(
                    state=state,
                    call=call,
                    result=result,
                    policy_decision=persisted_tool_call.policy_decision
                    if persisted_tool_call is not None
                    else None,
                )
                if persisted_tool_call is not None:
                    persisted_tool_call.human_request_id = request.id
                    self.session.add(persisted_tool_call)
                    self.session.commit()
                return self._merge(
                    state,
                    {
                        "tool_calls": tool_calls,
                        "changed_resources": changed_resources,
                        "human_request_id": request.id,
                        "pending_confirmation": True,
                        "message_blocks": [
                            {
                                "type": "human_request",
                                "content": {
                                    "id": request.id,
                                    "kind": request.kind,
                                    "prompt": request.prompt,
                                    "options": request.options,
                                },
                            }
                        ],
                    },
                )

        return self._merge(
            state,
            {
                "tool_calls": tool_calls,
                "changed_resources": changed_resources,
            },
        )

    def _create_human_request(
        self,
        state: AgentState,
        call: PlannedToolCall,
        result: ToolResult,
        policy_decision: str | None,
    ):
        kind = _human_request_kind(policy_decision)
        prompt = result.summary or f"确认执行 {call.tool_name}.{call.action_name}？"
        return create_human_request(
            session=self.session,
            conversation_id=state.conversation_id,
            kind=kind,
            prompt=prompt,
            options=_human_request_options(kind),
        )

    def _latest_tool_call(self, conversation_id: str | None) -> ToolCall | None:
        statement = select(ToolCall).order_by(ToolCall.created_at.desc())
        if conversation_id is not None:
            statement = statement.where(ToolCall.conversation_id == conversation_id)
        return self.session.exec(statement).first()


def _append_unique(values: list[str], additions: list[str]) -> list[str]:
    for value in additions:
        if value not in values:
            values.append(value)
    return values


def _human_request_kind(policy_decision: str | None) -> str:
    if policy_decision in {"clarify", "choose", "confirm"}:
        return policy_decision
    return "confirm"


def _human_request_options(kind: str) -> list[dict[str, str]]:
    if kind == "clarify":
        return []
    if kind == "choose":
        return [{"label": "取消", "value": "cancel"}]
    return [
        {"label": "确认", "value": "confirm"},
        {"label": "取消", "value": "cancel"},
    ]
