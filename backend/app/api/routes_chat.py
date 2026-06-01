from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from app.agent.schemas import AgentState, AssistantMessageBlock
from app.agent.v1_workflow import V1AgentWorkflow
from app.config import get_settings
from app.db.models import Conversation, HumanRequest, Message
from app.db.session import get_session
from app.llm.anthropic_provider import AnthropicProvider
from app.llm.openai_compatible_provider import OpenAICompatibleProvider
from app.llm.openai_provider import OpenAIProvider
from app.llm.provider import LLMProvider
from app.llm.rule_based import RuleBasedLLMProvider
from app.policy.guard import PolicyGuard
from app.tools.executor import ToolExecutor

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    messages: list[AssistantMessageBlock]
    human_request: "HumanRequestResponse | None"
    changed_resources: list[str]


class HumanRequestResponse(BaseModel):
    id: str
    kind: str
    prompt: str
    options: list[dict[str, Any]]
    status: str


SessionDependency = Annotated[Session, Depends(get_session)]


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, session: SessionDependency) -> ChatResponse:
    conversation = _get_or_create_conversation(session, request.conversation_id)
    session.add(Message(conversation_id=conversation.id, role="user", content=request.message))
    session.commit()

    workflow = V1AgentWorkflow(
        session=session,
        llm=_build_llm_provider(),
        tool_executor=ToolExecutor(session=session, policy_guard=PolicyGuard()),
    )
    result = workflow.run(AgentState(conversation_id=conversation.id, user_input=request.message))

    session.add(
        Message(
            conversation_id=conversation.id,
            role="assistant",
            content=result.response or str(result.message_blocks),
        )
    )
    session.commit()

    return ChatResponse(
        conversation_id=conversation.id,
        messages=[AssistantMessageBlock.model_validate(block) for block in result.message_blocks],
        human_request=_get_human_request_response(session, result.human_request_id),
        changed_resources=result.changed_resources,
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


def _get_human_request_response(
    session: Session,
    human_request_id: str | None,
) -> HumanRequestResponse | None:
    if human_request_id is None:
        return None
    request = session.get(HumanRequest, human_request_id)
    if request is None:
        return None
    return HumanRequestResponse(
        id=request.id,
        kind=request.kind,
        prompt=request.prompt,
        options=request.options,
        status=request.status,
    )


def _build_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "openai" and settings.openai_api_key:
        return OpenAIProvider(api_key=settings.openai_api_key, model=settings.llm_model)
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        return AnthropicProvider(api_key=settings.anthropic_api_key, model=settings.llm_model)
    if (
        settings.llm_provider == "openai_compatible"
        and settings.openai_compatible_api_key
        and settings.openai_compatible_base_url
    ):
        return OpenAICompatibleProvider(
            api_key=settings.openai_compatible_api_key,
            base_url=settings.openai_compatible_base_url,
            model=settings.openai_compatible_model,
        )
    return RuleBasedLLMProvider()
