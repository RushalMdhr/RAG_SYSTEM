
"""Conversation API routes."""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.retrieval_service import retrieve_chunks
from app.services.generation_service import generate_answer

router = APIRouter()


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
    document_id: Optional[str] = None
    limit: int = Field(default=5, ge=1, le=20)


@router.post("/chat")
async def chat(request: ChatRequest):
    try:
        # Retrieve relevant document chunks
        chunks = retrieve_chunks(
            query=request.query,
            limit=request.limit,
            document_id=request.document_id,
        )

        # Generate an answer using Ollama
        answer = await generate_answer(
            query=request.query,
            context_chunks=chunks,
        )

        return {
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

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Failed to process conversation.",
        ) from exc
