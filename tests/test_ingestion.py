import pytest

from app.models.document import Document
from app.services import ingestion_service


class FakeDatabase:
    def __init__(self):
        self.document = None
        self.committed = False
        self.rolled_back = False

    def add(self, document):
        self.document = document

    async def flush(self):
        return None

    async def commit(self):
        self.committed = True

    async def rollback(self):
        self.rolled_back = True


@pytest.mark.asyncio
async def test_process_document_stores_metadata_and_vectors(monkeypatch):
    db = FakeDatabase()
    monkeypatch.setattr(
        ingestion_service, "extract_text", lambda *_args: "content"
    )
    monkeypatch.setattr(
        ingestion_service, "chunk_document", lambda **_kwargs: ["content"]
    )
    monkeypatch.setattr(
        ingestion_service, "generate_embeddings", lambda _chunks: [[0.1] * 384]
    )
    monkeypatch.setattr(
        ingestion_service, "store_chunks", lambda **_kwargs: 1
    )

    result = await ingestion_service.process_document(
        content=b"content",
        filename="notes.txt",
        file_type=".txt",
        strategy="fixed",
        chunk_size=100,
        overlap=10,
        db=db,
    )

    assert isinstance(db.document, Document)
    assert db.document.filename == "notes.txt"
    assert db.document.total_chunks == 1
    assert db.committed is True
    assert result["stored_vectors"] == 1
    assert result["document_id"] == db.document.id


@pytest.mark.asyncio
async def test_process_document_rolls_back_when_vector_storage_fails(monkeypatch):
    db = FakeDatabase()
    monkeypatch.setattr(
        ingestion_service, "extract_text", lambda *_args: "content"
    )
    monkeypatch.setattr(
        ingestion_service, "chunk_document", lambda **_kwargs: ["content"]
    )
    monkeypatch.setattr(
        ingestion_service, "generate_embeddings", lambda _chunks: [[0.1] * 384]
    )

    def fail_store(**_kwargs):
        raise RuntimeError("Qdrant unavailable")

    monkeypatch.setattr(ingestion_service, "store_chunks", fail_store)

    with pytest.raises(RuntimeError, match="Qdrant unavailable"):
        await ingestion_service.process_document(
            content=b"content",
            filename="notes.txt",
            file_type=".txt",
            strategy="fixed",
            chunk_size=100,
            overlap=10,
            db=db,
        )

    assert db.rolled_back is True
    assert db.committed is False
