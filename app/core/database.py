"""Asynchronous PostgreSQL engine and session dependency."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from sqlalchemy.orm import DeclarativeBase
from app.core.config import get_settings


engine = create_async_engine(
    get_settings().database_url,
    echo=False,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

class Base(DeclarativeBase):
    """Base class for database models."""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session to an API request."""

    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Create database tables."""

    from app.models.document import Document  # noqa: F401
    from app.models.booking import Booking

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)