
"""Interview booking service."""

from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking


async def create_booking(
    name: str,
    email: str,
    interview_datetime: datetime,
    db: AsyncSession,
) -> dict:

    booking = Booking(
        name=name,
        email=email,
        interview_datetime=interview_datetime,
    )

    db.add(booking)
    await db.commit()
    await db.refresh(booking)

    return {
        "booking_id": booking.id,
        "name": booking.name,
        "email": booking.email,
        "interview_datetime": booking.interview_datetime.isoformat(),
        "status": booking.status,
    }
