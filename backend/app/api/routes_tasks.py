from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from app.db.session import get_session
from app.tasks.service import list_active_goals, list_today_tasks, mark_task_done

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class TaskResponse(BaseModel):
    id: str
    title: str
    status: str
    due_at: datetime | None


class GoalResponse(BaseModel):
    id: str
    title: str
    status: str


@router.get("/today", response_model=list[TaskResponse])
def today_tasks(session: Session = Depends(get_session)) -> list[TaskResponse]:
    return [
        TaskResponse(id=task.id, title=task.title, status=task.status, due_at=task.due_at)
        for task in list_today_tasks(session)
    ]


@router.get("/goals", response_model=list[GoalResponse])
def active_goals(session: Session = Depends(get_session)) -> list[GoalResponse]:
    return [
        GoalResponse(id=goal.id, title=goal.title, status=goal.status)
        for goal in list_active_goals(session)
    ]


@router.post("/{task_id}/done", response_model=TaskResponse)
def complete_task(task_id: str, session: Session = Depends(get_session)) -> TaskResponse:
    task = mark_task_done(session, task_id)
    return TaskResponse(id=task.id, title=task.title, status=task.status, due_at=task.due_at)
