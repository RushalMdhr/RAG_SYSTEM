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

    monkeypatch.setattr(conversation, "get_history", get_history)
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

    monkeypatch.setattr(conversation, "get_history", get_history)
    monkeypatch.setattr(conversation, "retrieve_chunks", retrieve_chunks)

    with caplog.at_level(logging.ERROR):
        with pytest.raises(HTTPException) as error:
            await conversation.chat(conversation.ChatRequest(query="Question"))

    assert error.value.status_code == 500
    assert error.value.detail == "Failed to process conversation."
    assert "Failed to process conversation." in caplog.text
    assert "backend unavailable" in caplog.text
