from collections.abc import Generator

from sqlalchemy import Engine, inspect, text
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

engine = create_engine(
    get_settings().database_url,
    connect_args={"check_same_thread": False}
    if get_settings().database_url.startswith("sqlite")
    else {},
)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)
    ensure_sqlite_schema(engine)


def ensure_sqlite_schema(db_engine: Engine) -> None:
    if db_engine.url.get_backend_name() != "sqlite":
        return

    inspector = inspect(db_engine)
    if "toolcall" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("toolcall")}
    columns = {
        "conversation_id": "VARCHAR",
        "human_request_id": "VARCHAR",
        "tool_name": "VARCHAR",
        "action_name": "VARCHAR",
        "risk_level": "VARCHAR",
        "requires_confirmation": "BOOLEAN NOT NULL DEFAULT 0",
        "policy_decision": "VARCHAR",
        "input": "JSON",
        "output_summary": "VARCHAR",
        "error_message": "VARCHAR",
        "status": "VARCHAR",
        "created_at": "DATETIME",
    }
    with db_engine.begin() as connection:
        for column_name, column_type in columns.items():
            if column_name not in existing_columns:
                statement = f"ALTER TABLE toolcall ADD COLUMN {column_name} {column_type}"
                connection.execute(text(statement))


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
