
"""Interview booking API."""

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.booking_extraction_service import extract_booking_details
from app.services.booking_service import create_booking

router = APIRouter()
logger = logging.getLogger(__name__)
email_adapter = TypeAdapter(EmailStr)


class BookingRequest(BaseModel):
    message: str


@router.post("/book")
async def book_interview(
    request: BookingRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        details = await extract_booking_details(request.message)

        required = ["name", "email", "date", "time"]
        missing = [
            field for field in required
            if not details.get(field)
        ]

        if missing:
            return {
                "status": "incomplete",
                "message": "Please provide the missing booking details.",
                "missing_fields": missing,
                "extracted_details": details,
            }

        if not isinstance(details["name"], str):
            raise ValueError("Invalid candidate name")
        name = details["name"].strip()
        if not name or len(name) > 150:
            raise ValueError("Invalid candidate name")
        if not isinstance(details["email"], str):
            raise ValueError("Invalid email")
        validated_email = email_adapter.validate_python(details["email"])
        if not isinstance(details["date"], str) or not isinstance(
            details["time"], str
        ):
            raise ValueError("Invalid interview date or time")

        interview_datetime = datetime.strptime(
            f"{details['date']} {details['time']}",
            "%Y-%m-%d %H:%M",
        )

        if interview_datetime <= datetime.now():
            raise HTTPException(
                status_code=400,
                detail="Interview date and time must be in the future.",
            )

        booking = await create_booking(
            name=name,
            email=str(validated_email),
            interview_datetime=interview_datetime,
            db=db,
        )

        return {
            "status": (
                "already_booked"
                if booking.get("already_booked", False)
                else "success"
            ),
            "message": "Interview booking confirmed.",
            "booking": booking,
        }

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid booking date, time or details.",
        ) from exc
    except Exception as exc:
        logger.exception("Failed to create interview booking.")
        raise HTTPException(
            status_code=500,
            detail="Failed to create interview booking.",
        ) from exc
