
import pytest
from app.services.generation_service import generate_answer


@pytest.mark.asyncio
async def test_generate_answer():
    chunks = [
        {
            "text": "Python is a high-level programming language.",
            "filename": "python.txt",
        }
    ]

    answer = await generate_answer(
        query="What is Python?",
        context_chunks=chunks,
    )

    assert isinstance(answer, str)
    assert len(answer) > 0
