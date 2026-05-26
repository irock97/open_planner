from datetime import UTC, datetime, timedelta

from sqlmodel import Session

from app.db.models import Reminder
from app.tasks.service import (
    create_goal_with_tasks,
    create_simple_task,
    list_active_goals,
    list_today_tasks,
    mark_task_done,
)


def test_create_simple_task(session: Session):
    task = create_simple_task(session, title="Email landlord", due_at=None)
    assert task.id
    assert task.title == "Email landlord"
    assert task.status == "todo"


def test_create_goal_with_tasks(session: Session):
    goal = create_goal_with_tasks(
        session,
        title="Prepare visa materials",
        task_titles=["Confirm visa type", "Collect passport scan"],
    )
    assert goal.title == "Prepare visa materials"
    assert len(goal.tasks) == 2
    assert goal.tasks[0].title == "Confirm visa type"


def test_list_today_tasks(session: Session):
    now = datetime.now(UTC)
    create_simple_task(session, title="Due today", due_at=now + timedelta(hours=2))
    create_simple_task(session, title="Due tomorrow", due_at=now + timedelta(days=1))
    tasks = list_today_tasks(session, now=now)
    assert [task.title for task in tasks] == ["Due today"]


def test_mark_task_done(session: Session):
    task = create_simple_task(session, title="Finish report", due_at=None)
    updated = mark_task_done(session, task.id)
    assert updated.status == "done"


def test_list_active_goals(session: Session):
    create_goal_with_tasks(session, title="Move apartment", task_titles=["Book movers"])
    goals = list_active_goals(session)
    assert [goal.title for goal in goals] == ["Move apartment"]


def test_due_reminder_can_be_created_with_task(session: Session):
    now = datetime.now(UTC)
    task = create_simple_task(session, title="Call bank", due_at=now)
    reminder = Reminder(task_id=task.id, message="Call bank", remind_at=now)
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    assert reminder.status == "pending"
