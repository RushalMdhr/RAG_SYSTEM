from datetime import datetime

import pytest

from app.models.booking import Booking
from app.services.booking_service import create_booking


class ExistingBookingSession:
    def __init__(self, booking):
        self.booking = booking
        self.committed = False

    async def scalar(self, _statement):
        return self.booking

    async def commit(self):
        self.committed = True

    async def refresh(self, _booking):
        return None

    async def rollback(self):
        return None


@pytest.mark.asyncio
async def test_create_booking_returns_existing_same_email_and_time():
    interview_datetime = datetime(2099, 12, 31, 12, 0)
    existing = Booking(
        id="existing-booking",
        name="Ada Lovelace",
        email="ada@example.com",
        interview_datetime=interview_datetime,
        status="confirmed",
    )
    db = ExistingBookingSession(existing)

    result = await create_booking(
        name="Ada Lovelace",
        email="ada@example.com",
        interview_datetime=interview_datetime,
        db=db,
    )

    assert result["booking_id"] == "existing-booking"
    assert result["already_booked"] is True
    assert db.committed is False
