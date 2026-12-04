
"""Redis-based conversation memory."""

import json
from redis.asyncio import Redis

from app.core.config import get_settings

settings = get_settings()

redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
)

async def get_history(session_id: str) -> list[dict]:       
    key = f"chat:{session_id}"
    messages = await redis_client.lrange(key, 0, -1)

    return [json.loads(message) for message in messages]


async def save_message(
    session_id: str,
    role: str,
    content: str,
) -> None:
    key = f"chat:{session_id}"

    message = json.dumps({
        "role": role,
        "content": content,
    })

    await redis_client.rpush(key, message)
    await redis_client.ltrim(key, -10, -1)
    await redis_client.expire(key, 86400)


async def clear_history(session_id: str) -> None:
    await redis_client.delete(f"chat:{session_id}")


async def get_booking_state(session_id: str) -> dict | None:
    value = await redis_client.get(f"booking:{session_id}")
    return json.loads(value) if value else None


async def save_booking_state(session_id: str, details: dict) -> None:
    await redis_client.set(
        f"booking:{session_id}",
        json.dumps(details),
        ex=86400,
    )


async def clear_booking_state(session_id: str) -> None:
    await redis_client.delete(f"booking:{session_id}")
