from datetime import UTC, datetime, time

from sqlmodel import Session, col, select

from app.db.models import Goal, Task, utc_now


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
