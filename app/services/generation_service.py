
"""Generate grounded answers using Ollama."""
import httpx

from app.core.config import get_settings


async def generate_answer(
    query: str,
    context_chunks: list[dict],
    history: list[dict] | None = None,
) -> str:
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if not context_chunks:
        return "I couldn't find relevant information in the uploaded documents."

    settings = get_settings()

    context = "\n\n".join(
        f"[Source {index + 1}]\n{chunk['text']}"
        for index, chunk in enumerate(context_chunks)
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful document-based assistant. "
                "Answer using the provided context and conversation history. "
                "If the context does not contain the answer, say so. "
                "Do not invent facts."
            ),
        }
    ]

#     messages = [
#         {
#             "role": "system",
#             "content": (
#                 "You are a helpful document-based assistant. "
#                 "Answer using only the provided context. "
#                 "If the context does not contain the answer, "
#                 "clearly say you don't have enough information. "
#                 "Do not invent facts."
#             ),
#         },
#         {
#             "role": "user",
#             "content": f"""
# Context:
# {context}

# Question:
# {query}

# Provide a clear and relevant answer.
# """,
#         },
#     ]
    if history:
        messages.extend(history)

    messages.append({
        "role": "user",
        "content": f"""
        Context:
        {context}

        Question:
        {query}

        Answer clearly using the context.
        """,
            })
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url.rstrip('/')}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.2},
            },
        )

        response.raise_for_status()
        result = response.json()

    return result["message"]["content"].strip()