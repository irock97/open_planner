from typing import Protocol

from app.agent.schemas import AgentState, UserEvent


class AgentWorkflow(Protocol):
    def run(self, state: AgentState) -> AgentState:
        raise NotImplementedError

    def resume(self, state: AgentState, event: UserEvent) -> AgentState:
        raise NotImplementedError
