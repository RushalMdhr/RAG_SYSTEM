import logging

import pytest
from fastapi import HTTPException

from app.api import conversation


@pytest.mark.asyncio
async def test_chat_returns_bad_request_for_invalid_query(monkeypatch):
    async def get_history(_session_id: str) -> list[dict]:
        return []

    def retrieve_chunks(**_kwargs: object) -> list[dict]:
        raise ValueError("Query cannot be empty")

    async def get_booking_state(_session_id: str) -> dict | None:
        return None

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "get_booking_state", get_booking_state)
    monkeypatch.setattr(conversation, "retrieve_chunks", retrieve_chunks)

    with pytest.raises(HTTPException) as error:
        await conversation.chat(conversation.ChatRequest(query=" "))

    assert error.value.status_code == 400
    assert error.value.detail == "Query cannot be empty"


@pytest.mark.asyncio
async def test_chat_logs_unexpected_error_without_exposing_it(
    monkeypatch,
    caplog,
):
    async def get_history(_session_id: str) -> list[dict]:
        return []

    def retrieve_chunks(**_kwargs: object) -> list[dict]:
        raise RuntimeError("backend unavailable")

    async def get_booking_state(_session_id: str) -> dict | None:
        return None

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "get_booking_state", get_booking_state)
    monkeypatch.setattr(conversation, "retrieve_chunks", retrieve_chunks)

    with caplog.at_level(logging.ERROR):
        with pytest.raises(HTTPException) as error:
            await conversation.chat(conversation.ChatRequest(query="Question"))

    assert error.value.status_code == 500
    assert error.value.detail == "Failed to process conversation."
    assert "Failed to process conversation." in caplog.text
    assert "backend unavailable" in caplog.text


@pytest.mark.asyncio
async def test_chat_collects_booking_details_one_at_a_time(monkeypatch):
    states: dict[str, dict] = {}
    extraction_results = {
        "Book an interview": {"name": "Ada Lovelace"},
        "ada@example.com": {"email": "ada@example.com"},
        "2099-12-31": {"date": "2099-12-31"},
        "12:00": {"time": "12:00"},
    }
    created: list[dict] = []

    async def get_booking_state(session_id: str) -> dict | None:
        return states.get(session_id)

    async def save_booking_state(session_id: str, details: dict) -> None:
        states[session_id] = details

    async def clear_booking_state(session_id: str) -> None:
        states.pop(session_id, None)

    async def extract_booking_details(message: str) -> dict:
        return extraction_results[message]

    async def create_booking(**kwargs: dict) -> dict:
        created.append(kwargs)
        return {"booking_id": "booking-1", "status": "confirmed"}

    async def no_op(*_args, **_kwargs) -> None:
        return None

    async def get_history(_session_id: str) -> list[dict]:
        return []

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "get_booking_state", get_booking_state)
    monkeypatch.setattr(conversation, "save_booking_state", save_booking_state)
    monkeypatch.setattr(conversation, "clear_booking_state", clear_booking_state)
    monkeypatch.setattr(
        conversation, "extract_booking_details", extract_booking_details
    )
    monkeypatch.setattr(conversation, "create_booking", create_booking)
    monkeypatch.setattr(conversation, "save_message", no_op)

    answers = []
    for query in extraction_results:
        response = await conversation.chat(
            conversation.ChatRequest(query=query, session_id="session-1"),
            db=None,
        )
        answers.append(response["answer"])

    assert answers == [
        conversation.BOOKING_PROMPTS["email"],
        conversation.BOOKING_PROMPTS["date"],
        conversation.BOOKING_PROMPTS["time"],
        "Interview booking confirmed and saved.",
    ]
    assert len(created) == 1
    assert created[0]["email"] == "ada@example.com"
    assert states == {}


@pytest.mark.asyncio
async def test_chat_does_not_save_invalid_booking_email(monkeypatch):
    states: dict[str, dict] = {}

    async def get_booking_state(_session_id: str) -> dict | None:
        return {"name": "Ada Lovelace"}

    async def save_booking_state(session_id: str, details: dict) -> None:
        states[session_id] = details

    async def extract_booking_details(_message: str) -> dict:
        return {"email": "not-an-email"}

    async def no_op(*_args, **_kwargs) -> None:
        return None

    async def get_history(_session_id: str) -> list[dict]:
        return []

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "get_booking_state", get_booking_state)
    monkeypatch.setattr(conversation, "save_booking_state", save_booking_state)
    monkeypatch.setattr(
        conversation, "extract_booking_details", extract_booking_details
    )
    monkeypatch.setattr(conversation, "save_message", no_op)

    response = await conversation.chat(
        conversation.ChatRequest(query="not-an-email", session_id="session-2"),
        db=None,
    )

    assert "email doesn't look valid" in response["answer"]
    assert states["session-2"]["email"] is None
    assert response["booking"] is None


@pytest.mark.asyncio
async def test_chat_uses_prior_turn_for_followup_and_returns_source(monkeypatch):
    received = {}
    history = [
        {"role": "user", "content": "What does the report say about hiring?"},
        {"role": "assistant", "content": "It describes hiring trends."},
    ]

    async def get_history(_session_id: str) -> list[dict]:
        return history

    async def get_booking_state(_session_id: str) -> dict | None:
        return None

    def retrieve_chunks(**kwargs: object) -> list[dict]:
        received["retrieval_query"] = kwargs["query"]
        return [{
            "text": "The report expects hiring to increase.",
            "filename": "report.pdf",
            "document_id": "doc-1",
            "chunk_index": 2,
            "similarity_score": 0.88,
        }]

    async def generate_answer(**kwargs: object) -> str:
        received["history"] = kwargs["history"]
        return "It expects hiring to increase."

    async def no_op(*_args, **_kwargs) -> None:
        return None

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "get_booking_state", get_booking_state)
    monkeypatch.setattr(conversation, "retrieve_chunks", retrieve_chunks)
    monkeypatch.setattr(conversation, "generate_answer", generate_answer)
    monkeypatch.setattr(conversation, "save_message", no_op)

    response = await conversation.chat(
        conversation.ChatRequest(
            query="What about that?",
            session_id="followup-session",
        ),
        db=None,
    )

    assert "What does the report say about hiring?" in received["retrieval_query"]
    assert received["history"] == history
    assert response["sources"][0]["document_id"] == "doc-1"
    assert response["sources"][0]["chunk_index"] == 2


@pytest.mark.asyncio
async def test_chat_does_not_confirm_booking_when_database_save_fails(monkeypatch):
    state = {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "date": "2099-12-31",
        "time": "12:00",
    }

    async def get_history(_session_id: str) -> list[dict]:
        return []

    async def get_booking_state(_session_id: str) -> dict:
        return state

    async def extract_booking_details(_message: str) -> dict:
        return {}

    async def fail_create_booking(**_kwargs: dict) -> dict:
        raise RuntimeError("database unavailable")

    async def no_op(*_args, **_kwargs) -> None:
        return None

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "get_booking_state", get_booking_state)
    monkeypatch.setattr(
        conversation, "extract_booking_details", extract_booking_details
    )
    monkeypatch.setattr(conversation, "create_booking", fail_create_booking)
    monkeypatch.setattr(conversation, "save_message", no_op)

    with pytest.raises(HTTPException) as error:
        await conversation.chat(
            conversation.ChatRequest(query="confirm", session_id="session-3"),
            db=None,
        )

    assert error.value.status_code == 500
    assert "confirmed" not in error.value.detail.lower()
