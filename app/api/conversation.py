
"""Conversation API routes."""

import logging
import re
from datetime import datetime
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.retrieval_service import retrieve_chunks
from app.services.generation_service import generate_answer
from app.services.booking_extraction_service import extract_booking_details
from app.services.booking_service import create_booking
from app.services.memory_service import (
    get_history,
    save_message,
    clear_history,
    get_booking_state,
    save_booking_state,
    clear_booking_state,
)

router = APIRouter()
logger = logging.getLogger(__name__)
email_adapter = TypeAdapter(EmailStr)

BOOKING_FIELDS = ("name", "email", "date", "time")
BOOKING_PROMPTS = {
    "name": "What is the candidate's full name?",
    "email": "What email address should I use for the booking?",
    "date": "What date would you like? Please use YYYY-MM-DD.",
    "time": "What time would you like? Please use 24-hour HH:MM format.",
}


def _is_booking_request(query: str) -> bool:
    text = query.casefold()
    has_action = re.search(
        r"\b(book|booking|schedule|arrange|reschedule|set[\s-]+up)\b", text
    )
    return bool(has_action and re.search(r"\b(interview|appointment)\b", text))


def _merge_booking_details(existing: dict, extracted: dict) -> dict:
    details = {
        field: existing.get(field)
        for field in BOOKING_FIELDS
    }
    for field in BOOKING_FIELDS:
        value = extracted.get(field)
        if isinstance(value, str) and value.strip():
            details[field] = value.strip()
    return details


def _validate_booking_details(details: dict) -> str | None:
    name = details.get("name")
    if name is not None:
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name.strip()) > 150
        ):
            details["name"] = None
            return "name"

    email = details.get("email")
    if email is not None:
        try:
            details["email"] = str(email_adapter.validate_python(email))
        except (ValidationError, TypeError):
            details["email"] = None
            return "email"

    date_value = details.get("date")
    if date_value is not None:
        try:
            parsed_date = datetime.strptime(date_value, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            details["date"] = None
            return "date"

    time_value = details.get("time")
    if time_value is not None:
        try:
            datetime.strptime(time_value, "%H:%M")
        except (ValueError, TypeError):
            details["time"] = None
            return "time"

    if date_value is not None and time_value is not None:
        interview_datetime = datetime.combine(
            parsed_date,
            datetime.strptime(time_value, "%H:%M").time(),
        )
        if interview_datetime <= datetime.now():
            details["date"] = None
            return "date"

    return None


async def _handle_booking(
    request: "ChatRequest",
    pending: dict | None,
    db: AsyncSession,
) -> dict:
    extracted = await extract_booking_details(request.query)
    details = _merge_booking_details(pending or {}, extracted)
    invalid_field = _validate_booking_details(details)

    if invalid_field:
        await save_booking_state(request.session_id, details)
        response = (
            f"That {invalid_field} doesn't look valid. "
            f"{BOOKING_PROMPTS[invalid_field]}"
        )
    else:
        missing = [field for field in BOOKING_FIELDS if not details.get(field)]
        if missing:
            next_field = missing[0]
            await save_booking_state(request.session_id, details)
            response = BOOKING_PROMPTS[next_field]
        else:
            interview_datetime = datetime.strptime(
                f"{details['date']} {details['time']}",
                "%Y-%m-%d %H:%M",
            )
            booking = await create_booking(
                name=details["name"],
                email=details["email"],
                interview_datetime=interview_datetime,
                db=db,
            )
            await clear_booking_state(request.session_id)
            response = "Interview booking confirmed and saved."
            await save_message(request.session_id, "user", request.query)
            await save_message(request.session_id, "assistant", response)
            return {
                "session_id": request.session_id,
                "query": request.query,
                "answer": response,
                "booking": booking,
                "sources": [],
            }

    await save_message(request.session_id, "user", request.query)
    await save_message(request.session_id, "assistant", response)
    return {
        "session_id": request.session_id,
        "query": request.query,
        "answer": response,
        "booking": None,
        "sources": [],
    }


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
    session_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1,
    )
    document_id: str | None = None
    limit: int = Field(default=5, ge=1, le=20)


@router.post("/chat")
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")

        history = await get_history(request.session_id)
        pending_booking = await get_booking_state(request.session_id)

        if pending_booking is not None or _is_booking_request(request.query):
            return await _handle_booking(request, pending_booking, db)

        retrieval_query = request.query
        last_user_message = next(
            (
                message.get("content", "")
                for message in reversed(history)
                if message.get("role") == "user"
            ),
            "",
        )
        if last_user_message and re.search(
            r"\b(it|they|them|this|that|these|those|what about|and|why)\b",
            request.query.casefold(),
        ):
            retrieval_query = f"{last_user_message}\n{request.query}"

        chunks = retrieve_chunks(
            query=retrieval_query,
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
                    "document_id": chunk.get("document_id"),
                    "chunk_index": chunk["chunk_index"],
                    "similarity_score": chunk["similarity_score"],
                }
                for chunk in chunks
            ],
        }

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to process conversation.")
        raise HTTPException(
            status_code=500,
            detail="Failed to process conversation.",
        ) from exc


@router.delete("/chat/{session_id}")
async def delete_chat(session_id: str):
    await clear_history(session_id)
    await clear_booking_state(session_id)
    return {"message": "Conversation history cleared."}
