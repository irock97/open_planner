from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db.models import HumanRequest, ToolCall, utc_now
from app.db.session import get_session
from app.human.service import HUMAN_REQUEST_TTL, answer_human_request, get_pending_human_request
from app.policy.guard import PolicyGuard
from app.tools.executor import ToolExecutor

router = APIRouter(prefix="/api/human-requests", tags=["human-requests"])
SessionDependency = Annotated[Session, Depends(get_session)]


class HumanRequestResponse(BaseModel):
    id: str
    kind: str
    prompt: str
    options: list[dict[str, Any]]
    status: str
    response: dict[str, Any] | None = None


class HumanRequestAnswer(BaseModel):
    response: dict[str, Any]


@router.get("/pending", response_model=HumanRequestResponse | None)
def pending_human_request(session: SessionDependency) -> HumanRequestResponse | None:
    request = get_pending_human_request(session)
    if request is None:
        return None
    return _to_response(request)


@router.post("/{request_id}/answer", response_model=HumanRequestResponse)
def answer_request(
    request_id: str,
    answer: HumanRequestAnswer,
    session: SessionDependency,
) -> HumanRequestResponse:
    request = session.get(HumanRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Human request not found")
    if request.status != "pending":
        raise HTTPException(status_code=409, detail="Human request is not pending")
    if _is_expired(request):
        request.status = "expired"
        request.updated_at = utc_now()
        session.add(request)
        session.commit()
        raise HTTPException(status_code=409, detail="Human request expired")

    if answer.response.get("value") == "cancel" or answer.response.get("confirmed") is False:
        request.status = "cancelled"
        request.response = answer.response
        request.updated_at = utc_now()
        session.add(request)
        session.commit()
        session.refresh(request)
        return _to_response(request)

    try:
        answered = answer_human_request(session, request_id, answer.response)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    _execute_confirmed_tool_call(session, answered)
    return _to_response(answered)


def _to_response(request: HumanRequest) -> HumanRequestResponse:
    return HumanRequestResponse(
        id=request.id,
        kind=request.kind,
        prompt=request.prompt,
        options=request.options,
        status=request.status,
        response=request.response,
    )


def _is_expired(request: HumanRequest) -> bool:
    updated_at = request.updated_at
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=utc_now().tzinfo)
    return utc_now() - updated_at > HUMAN_REQUEST_TTL


def _execute_confirmed_tool_call(session: Session, request: HumanRequest) -> None:
    if request.kind != "confirm":
        return
    statement = select(ToolCall).where(ToolCall.human_request_id == request.id)
    tool_call = session.exec(statement).first()
    if tool_call is None:
        return
    ToolExecutor(session=session, policy_guard=PolicyGuard()).execute_confirmed_tool_call(tool_call)
