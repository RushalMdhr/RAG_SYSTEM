
"""Extract interview booking details using Ollama."""

import json
import httpx

from app.core.config import get_settings


async def extract_booking_details(message: str) -> dict:
    settings = get_settings()

    prompt = f"""
Extract interview booking details from the user's message.

Return ONLY valid JSON with these fields:
{{
    "name": "string or null",
    "email": "string or null",
    "date": "YYYY-MM-DD or null",
    "time": "HH:MM (24-hour) or null"
}}

Do not guess missing information.
If a field is missing, return null.

User message: {message}
"""

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url.rstrip('/')}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "stream": False,
                "format": "json",
                "options": {"temperature": 0},
            },
        )

        response.raise_for_status()

    content = response.json()["message"]["content"]
    return json.loads(content)
