"""Orchestrate document ingestion."""

from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.services.document_service import extract_text
from app.services.chunking_service import chunk_document
from app.services.embedding_service import generate_embeddings
from app.services.qdrant_service import store_chunks


async def process_document(
    content: bytes,
    filename: str,
    file_type: str,
    strategy: str,
    chunk_size: int,
    overlap: int,
    db: AsyncSession,
) -> dict:
    """Extract, chunk, embed, and store an uploaded document."""

    # 1. Extract text
    extracted_text = extract_text(content, file_type)

    # 2. Generate chunks
    chunks = chunk_document(
        text=extracted_text,
        strategy=strategy,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    # 3. Generate embeddings
    embeddings = generate_embeddings(chunks)

    # 4. Generate document ID
    document_id = str(uuid4())

    # 5. Store document metadata in PostgreSQL
    document = Document(
        id=document_id,
        filename=filename,
        file_type=file_type,
        total_chunks=len(chunks),
        status="processed",
    )

    db.add(document)
    await db.flush()

    # 6. Store vectors and chunks in Qdrant
    try:
        stored_count = store_chunks(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
            filename=filename,
        )

        await db.commit()

    except Exception:
        await db.rollback()
        raise

    return {
        "document_id": document_id,
        "filename": filename,
        "extracted_characters": len(extracted_text),
        "total_chunks": len(chunks),
        "stored_vectors": stored_count,
        "chunking_strategy": strategy,
    }