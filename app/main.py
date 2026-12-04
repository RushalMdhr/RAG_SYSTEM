"""FastAPI application entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.conversation import router as conversation_router
from app.api.ingestion import router as ingestion_router
from app.core.config import get_settings
from app.core.database import engine, init_db
from app.api.booking import router as booking_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize database and release resources."""

    await init_db()

    yield

    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Backend API foundation for Palm Mind AI.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.include_router(
    ingestion_router,
    prefix="/api/v1/ingestion",
    tags=["ingestion"],
)

app.include_router(
    booking_router,
    prefix="/api/v1/bookings",
    tags=["Bookings"],
)

app.include_router(
    conversation_router,
    prefix="/api/v1/conversations",
    tags=["conversations"],
)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok"}
