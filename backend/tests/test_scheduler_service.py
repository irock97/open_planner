from datetime import UTC, datetime, timedelta

from sqlmodel import Session

from app.db.models import Reminder
from app.scheduler.service import collect_due_reminders, create_scheduler


def test_collect_due_reminders_marks_due_items_sent(session: Session):
    now = datetime.now(UTC)
    due = Reminder(message="Due reminder", remind_at=now - timedelta(minutes=1))
    future = Reminder(message="Future reminder", remind_at=now + timedelta(minutes=10))
    session.add(due)
    session.add(future)
    session.commit()

    reminders = collect_due_reminders(session, now=now)

    assert [reminder.message for reminder in reminders] == ["Due reminder"]
    assert reminders[0].status == "sent"


def test_create_scheduler_registers_due_reminder_job():
    scheduler = create_scheduler()
    jobs = scheduler.get_jobs()
    assert len(jobs) == 1
    assert jobs[0].id == "due-reminders"
