from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import Column
from sqlalchemy.types import JSON
from sqlmodel import Field, Relationship, SQLModel


def new_id() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(UTC)


class Goal(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    title: str
    description: str | None = None
    status: str = "active"
    priority: int = 3
    deadline: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    tasks: list["Task"] = Relationship(back_populates="goal")
    reminders: list["Reminder"] = Relationship(back_populates="goal")


class Task(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    goal_id: str | None = Field(default=None, foreign_key="goal.id")
    title: str
    description: str | None = None
    status: str = "todo"
    priority: int = 3
    due_at: datetime | None = None
    estimated_minutes: int | None = None
    source: str = "chat"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    goal: Goal | None = Relationship(back_populates="tasks")
    reminders: list["Reminder"] = Relationship(back_populates="task")


class Reminder(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    task_id: str | None = Field(default=None, foreign_key="task.id")
    goal_id: str | None = Field(default=None, foreign_key="goal.id")
    message: str
    remind_at: datetime
    channel: str = "web"
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)

    task: Task | None = Relationship(back_populates="reminders")
    goal: Goal | None = Relationship(back_populates="reminders")


class Memory(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    key: str = Field(index=True)
    value: dict[str, Any] = Field(sa_column=Column(JSON))
    category: str
    confidence: float = 1.0
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Conversation(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    channel: str = "web"
    external_thread_id: str | None = None
    status: str = "open"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    messages: list["Message"] = Relationship(back_populates="conversation")
    tool_calls: list["ToolCall"] = Relationship(back_populates="conversation")


class HumanRequest(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str = Field(foreign_key="conversation.id")
    kind: str
    prompt: str
    options: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    status: str = "pending"
    response: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Message(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str = Field(foreign_key="conversation.id")
    role: str
    content: str
    created_at: datetime = Field(default_factory=utc_now)

    conversation: Conversation = Relationship(back_populates="messages")


class ToolCall(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    conversation_id: str | None = Field(default=None, foreign_key="conversation.id")
    human_request_id: str | None = Field(default=None, foreign_key="humanrequest.id")
    tool_name: str
    action_name: str | None = None
    risk_level: str | None = None
    requires_confirmation: bool = False
    policy_decision: str | None = None
    input: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    output_summary: str | None = None
    error_message: str | None = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)

    conversation: Conversation | None = Relationship(back_populates="tool_calls")
