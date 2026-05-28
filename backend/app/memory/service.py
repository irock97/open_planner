from typing import Any

from sqlmodel import Session, select

from app.db.models import Memory, utc_now


def list_memories(session: Session) -> list[Memory]:
    return list(session.exec(select(Memory).order_by(Memory.updated_at.desc())).all())


def save_memory(
    session: Session,
    key: str,
    value: dict[str, Any],
    category: str,
    confidence: float = 1.0,
) -> Memory:
    existing = session.exec(select(Memory).where(Memory.key == key)).first()
    if existing is not None:
        existing.value = value
        existing.category = category
        existing.confidence = confidence
        existing.updated_at = utc_now()
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return existing

    memory = Memory(
        key=key,
        value=value,
        category=category,
        confidence=confidence,
    )
    session.add(memory)
    session.commit()
    session.refresh(memory)
    return memory
