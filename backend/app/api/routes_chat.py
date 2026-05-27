from typing import Annotated, Any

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


SessionDependency = Annotated[Session, Depends(get_session)]


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, session: SessionDependency) -> ChatResponse:
    conversation = _get_or_create_conversation(session, request.conversation_id)
    session.add(Message(conversation_id=conversation.id, role="user", content=request.message))
    session.commit()

    workflow = SimpleAgentWorkflow(session)
    result = workflow.run(AgentState(conversation_id=conversation.id, user_input=request.message))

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
