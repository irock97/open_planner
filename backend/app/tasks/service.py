from datetime import UTC, datetime, time
from typing import Any

from sqlmodel import Session, col, select

from app.db.models import Goal, Reminder, Task, utc_now


def create_simple_task(session: Session, title: str, due_at: datetime | None) -> Task:
    task = Task(title=title, due_at=due_at)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


def create_goal_with_tasks(session: Session, title: str, task_titles: list[str]) -> Goal:
    goal = Goal(title=title)
    session.add(goal)
    session.commit()
    session.refresh(goal)

    for task_title in task_titles:
        session.add(Task(goal_id=goal.id, title=task_title))

    session.commit()
    session.refresh(goal)
    return goal


def list_open_tasks(session: Session) -> list[Task]:
    statement = (
        select(Task)
        .where(col(Task.status).in_(["todo", "doing", "blocked"]))
        .order_by(Task.created_at)
    )
    return list(session.exec(statement).all())


def find_tasks_by_title(session: Session, query: str) -> list[Task]:
    normalized_query = query.strip()
    if not normalized_query:
        return []
    statement = (
        select(Task)
        .where(Task.title.ilike(f"%{normalized_query}%"))
        .order_by(Task.created_at)
    )
    return list(session.exec(statement).all())


def update_task(session: Session, task_id: str, **changes: Any) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise ValueError(f"Task not found: {task_id}")

    for key, value in changes.items():
        if not hasattr(task, key):
            raise ValueError(f"Unsupported task field: {key}")
        setattr(task, key, value)

    task.updated_at = utc_now()
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


def create_reminder(
    session: Session,
    message: str,
    remind_at: datetime,
    task_id: str | None = None,
    goal_id: str | None = None,
) -> Reminder:
    reminder = Reminder(
        task_id=task_id,
        goal_id=goal_id,
        message=message,
        remind_at=remind_at,
    )
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder


def list_today_tasks(session: Session, now: datetime | None = None) -> list[Task]:
    current = now or utc_now()
    start = datetime.combine(current.date(), time.min, tzinfo=UTC)
    end = datetime.combine(current.date(), time.max, tzinfo=UTC)
    statement = (
        select(Task)
        .where(Task.due_at >= start)
        .where(Task.due_at <= end)
        .where(col(Task.status).in_(["todo", "doing", "blocked"]))
        .order_by(Task.due_at)
    )
    return list(session.exec(statement).all())


def list_active_goals(session: Session) -> list[Goal]:
    statement = select(Goal).where(Goal.status == "active").order_by(Goal.created_at)
    return list(session.exec(statement).all())


def mark_task_done(session: Session, task_id: str) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise ValueError(f"Task not found: {task_id}")
    task.status = "done"
    task.updated_at = utc_now()
    session.add(task)
    session.commit()
    session.refresh(task)
    return task
