
"""Interview booking service."""

from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking


async def create_booking(
    name: str,
    email: str,
    interview_datetime: datetime,
    db: AsyncSession,
) -> dict:

    try:
        existing = await db.scalar(
            select(Booking).where(
                Booking.email == email,
                Booking.interview_datetime == interview_datetime,
            )
        )
        if existing is not None:
            booking = existing
        else:
            booking = Booking(
                name=name,
                email=email,
                interview_datetime=interview_datetime,
            )
            db.add(booking)
            await db.commit()
            await db.refresh(booking)
    except Exception:
        await db.rollback()
        raise

    return {
        "booking_id": booking.id,
        "name": booking.name,
        "email": booking.email,
        "interview_datetime": booking.interview_datetime.isoformat(),
        "status": booking.status,
        "already_booked": existing is not None,
    }
