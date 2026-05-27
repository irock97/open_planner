from datetime import UTC, datetime, timedelta

import pytest
from sqlmodel import Session

from app.db.models import HumanRequest
from app.human.service import (
    answer_human_request,
    create_human_request,
    get_pending_human_request,
)


def test_create_and_get_pending_human_request(session: Session):
    request = create_human_request(
        session,
        conversation_id="c1",
        kind="confirm",
        prompt="确认创建 1 个任务？",
        options=[{"label": "确认", "value": "confirm"}],
    )

    pending = get_pending_human_request(session)

    assert pending is not None
    assert pending.id == request.id
    assert pending.status == "pending"


def test_answer_human_request_once(session: Session):
    request = create_human_request(
        session,
        conversation_id="c1",
        kind="confirm",
        prompt="确认？",
        options=[],
    )

    answered = answer_human_request(session, request.id, {"confirmed": True})

    assert answered.status == "answered"
    assert answered.response == {"confirmed": True}

    with pytest.raises(ValueError, match="not pending"):
        answer_human_request(session, request.id, {"confirmed": True})


def test_answer_human_request_rejects_stale_session_duplicate(session: Session):
    request = create_human_request(
        session,
        conversation_id="c1",
        kind="confirm",
        prompt="确认？",
        options=[],
    )
    bind = session.get_bind()

    with Session(bind) as stale_session, Session(bind) as fresh_session:
        stale_request = stale_session.get(HumanRequest, request.id)
        assert stale_request is not None
        assert stale_request.status == "pending"

        first = answer_human_request(fresh_session, request.id, {"confirmed": True})
        assert first.response == {"confirmed": True}

        with pytest.raises(ValueError, match="not pending"):
            answer_human_request(stale_session, request.id, {"confirmed": False})


def test_get_pending_expires_old_request(session: Session):
    request = HumanRequest(
        conversation_id="c1",
        kind="confirm",
        prompt="确认？",
        options=[],
        updated_at=datetime.now(UTC) - timedelta(hours=25),
    )
    session.add(request)
    session.commit()

    assert get_pending_human_request(session) is None
    expired = session.get(HumanRequest, request.id)
    assert expired is not None
    assert expired.status == "expired"
