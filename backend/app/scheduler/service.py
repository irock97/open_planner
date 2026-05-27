from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session, select

from app.db.models import Reminder, utc_now
from app.db.session import engine


def collect_due_reminders(session: Session, now: datetime | None = None) -> list[Reminder]:
    current = now or utc_now()
    statement = (
        select(Reminder)
        .where(Reminder.status == "pending")
        .where(Reminder.remind_at <= current)
        .order_by(Reminder.remind_at)
    )
    reminders = list(session.exec(statement).all())
    for reminder in reminders:
        reminder.status = "sent"
        session.add(reminder)
    session.commit()
    for reminder in reminders:
        session.refresh(reminder)
    return reminders


def run_due_reminder_job() -> None:
    with Session(engine) as session:
        collect_due_reminders(session)


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        run_due_reminder_job,
        trigger="interval",
        seconds=60,
        id="due-reminders",
        replace_existing=True,
    )
    return scheduler
