from sqlmodel import Session

from app.memory.service import list_memories, save_memory


def test_memory_save_and_list(session: Session):
    memory = save_memory(
        session,
        key="work_style",
        value={"preference": "morning"},
        category="preference",
    )

    memories = list_memories(session)

    assert memories[0].id == memory.id
    assert memories[0].key == "work_style"
    assert memories[0].value == {"preference": "morning"}


def test_memory_update_existing_key(session: Session):
    first = save_memory(
        session,
        key="work_style",
        value={"preference": "morning"},
        category="preference",
    )

    updated = save_memory(
        session,
        key="work_style",
        value={"preference": "afternoon"},
        category="preference",
        confidence=0.8,
    )

    memories = list_memories(session)

    assert updated.id == first.id
    assert len(memories) == 1
    assert memories[0].value == {"preference": "afternoon"}
    assert memories[0].confidence == 0.8
