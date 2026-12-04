
import pytest
from app.services.generation_service import generate_answer


@pytest.mark.asyncio
async def test_generate_answer_uses_context_and_history(monkeypatch):
    chunks = [
        {
            "text": "Python is a high-level programming language.",
            "filename": "python.txt",
        }
    ]
    request_data = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"message": {"content": "Python is a programming language."}}

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, _url, *, json):
            request_data.update(json)
            return FakeResponse()

    monkeypatch.setattr(
        "app.services.generation_service.httpx.AsyncClient", FakeClient
    )

    answer = await generate_answer(
        query="What is Python?",
        context_chunks=chunks,
        history=[{"role": "user", "content": "Tell me about languages."}],
    )

    assert answer == "Python is a programming language."
    assert any("Python is a high-level" in msg["content"] for msg in request_data["messages"])
    assert request_data["messages"][1]["content"] == "Tell me about languages."


@pytest.mark.asyncio
async def test_generate_answer_returns_fallback_without_context():
    answer = await generate_answer(query="Question?", context_chunks=[])

    assert answer == "I couldn't find relevant information in the uploaded documents."
