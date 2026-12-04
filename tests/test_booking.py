from datetime import datetime

import pytest
from fastapi import HTTPException

from app.api import booking


@pytest.mark.asyncio
async def test_book_interview_validates_email_and_creates_booking(monkeypatch):
    async def extract_booking_details(_message: str) -> dict[str, str]:
        return {
            "name": "Ada Lovelace",
            "email": "ada@example.com",
            "date": "2099-12-31",
            "time": "12:00",
        }

    async def create_booking(**kwargs: object) -> dict[str, object]:
        return {
            "email": kwargs["email"],
            "interview_datetime": kwargs["interview_datetime"],
        }

    monkeypatch.setattr(
        booking,
        "extract_booking_details",
        extract_booking_details,
    )
    monkeypatch.setattr(booking, "create_booking", create_booking)

    result = await booking.book_interview(
        booking.BookingRequest(message="Book an interview."),
        db=None,
    )

    assert result["status"] == "success"
    assert result["booking"]["email"] == "ada@example.com"
    assert result["booking"]["interview_datetime"] == datetime(
        2099, 12, 31, 12, 0
    )


@pytest.mark.asyncio
async def test_book_interview_rejects_invalid_email(monkeypatch):
    async def extract_booking_details(_message: str) -> dict[str, str]:
        return {
            "name": "Ada Lovelace",
            "email": "not-an-email",
            "date": "2099-12-31",
            "time": "12:00",
        }

    monkeypatch.setattr(
        booking,
        "extract_booking_details",
        extract_booking_details,
    )

    with pytest.raises(HTTPException) as error:
        await booking.book_interview(
            booking.BookingRequest(message="Book an interview."),
            db=None,
        )

    assert error.value.status_code == 400
    assert error.value.detail == "Invalid booking date, time or details."
