"""Retrieve relevant document chunks from Qdrant."""

from qdrant_client import QdrantClient

from app.core.config import get_settings
from app.services.embedding_service import generate_query_embedding


settings = get_settings()


def retrieve_chunks(
    query: str,
    limit: int = 5,
    document_id: str | None = None,
) -> list[dict]:
    """Find the most relevant chunks for a user's query."""

    if not query.strip():
        raise ValueError("Query cannot be empty")

    if limit < 1:
        raise ValueError("Limit must be at least 1")

    # 1. Convert user query into an embedding
    query_vector = generate_query_embedding(query)

    # 2. Connect to Qdrant
    client = QdrantClient(url=settings.qdrant_url)

    # 3. Search Qdrant
    search_result = client.query_points(
        collection_name=settings.qdrant_collection_name,
        query=query_vector,
        limit=limit,
        query_filter=(
            {
                "must": [
                    {
                        "key": "document_id",
                        "match": {"value": document_id},
                    }
                ]
            }
            if document_id
            else None
        ),
        with_payload=True,
    )

    # 4. Extract matching chunks
    results = []

    for point in search_result.points:
        results.append(
            {
                "text": point.payload.get("text", ""),
                "filename": point.payload.get("filename", ""),
                "document_id": point.payload.get("document_id", ""),
                "chunk_index": point.payload.get("chunk_index", 0),
                "similarity_score": point.score,
            }
        )

    return results