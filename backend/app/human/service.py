from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import update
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
    if _is_expired(request.updated_at):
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
    if _is_expired(request.updated_at):
        request.status = "expired"
        request.updated_at = utc_now()
        session.add(request)
        session.commit()
        raise ValueError(f"Human request expired: {request_id}")
    statement = (
        update(HumanRequest)
        .where(HumanRequest.id == request_id)
        .where(HumanRequest.status == "pending")
        .values(status="answered", response=response, updated_at=utc_now())
    )
    result = session.execute(statement)
    if result.rowcount != 1:
        session.rollback()
        raise ValueError(f"Human request is not pending: {request_id}")
    session.commit()
    session.refresh(request)
    return request


def _is_expired(updated_at: datetime) -> bool:
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=UTC)
    return utc_now() - updated_at > HUMAN_REQUEST_TTL
