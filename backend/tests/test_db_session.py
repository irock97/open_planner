from sqlalchemy import inspect, text
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from app.db.session import ensure_sqlite_schema


def test_ensure_sqlite_schema_adds_v1_tool_call_columns():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE toolcall (
                    id VARCHAR PRIMARY KEY,
                    conversation_id VARCHAR,
                    tool_name VARCHAR NOT NULL,
                    input JSON NOT NULL,
                    status VARCHAR NOT NULL
                )
                """
            )
        )

    ensure_sqlite_schema(engine)

    columns = {column["name"] for column in inspect(engine).get_columns("toolcall")}
    assert "conversation_id" in columns
    assert "human_request_id" in columns
    assert "tool_name" in columns
    assert "action_name" in columns
    assert "risk_level" in columns
    assert "requires_confirmation" in columns
    assert "policy_decision" in columns
    assert "input" in columns
    assert "output_summary" in columns
    assert "error_message" in columns
    assert "status" in columns
    assert "created_at" in columns
