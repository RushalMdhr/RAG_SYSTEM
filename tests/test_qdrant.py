from uuid import uuid4

from app.services.embedding_service import generate_embeddings
from app.services.qdrant_service import store_chunks


def test_qdrant_storage():
    chunks = [
        "Python is a programming language.",
        "FastAPI is a Python web framework.",
    ]

    embeddings = generate_embeddings(chunks)

    stored_count = store_chunks(
        chunks=chunks,
        embeddings=embeddings,
        document_id=str(uuid4()),
        filename="test.txt",
    )

    assert stored_count == 2