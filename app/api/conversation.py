
"""Conversation API routes."""

from uuid import uuid4
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.retrieval_service import retrieve_chunks
from app.services.generation_service import generate_answer
from app.services.memory_service import (
    get_history,
    save_message,
    clear_history,
)

router = APIRouter()


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
    session_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1,
    )
    document_id: str | None = None
    limit: int = Field(default=5, ge=1, le=20)


@router.post("/chat")
async def chat(request: ChatRequest):
    try:
        history = await get_history(request.session_id)

        chunks = retrieve_chunks(
            query=request.query,
            limit=request.limit,
            document_id=request.document_id,
        )

        answer = await generate_answer(
            query=request.query,
            context_chunks=chunks,
            history=history,
        )

        await save_message(request.session_id, "user", request.query)
        await save_message(request.session_id, "assistant", answer)

        return {
            "session_id": request.session_id,
            "query": request.query,
            "answer": answer,
            "sources": [
                {
                    "filename": chunk["filename"],
                    "chunk_index": chunk["chunk_index"],
                    "similarity_score": chunk["similarity_score"],
                }
                for chunk in chunks
            ],
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Failed to process conversation.",
        ) from exc


@router.delete("/chat/{session_id}")
async def delete_chat(session_id: str):
    await clear_history(session_id)
    return {"message": "Conversation history cleared."}
