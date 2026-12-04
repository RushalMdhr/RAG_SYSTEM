from uuid import uuid4

from app.services.qdrant_service import store_chunks


def test_qdrant_storage(monkeypatch):
    chunks = [
        "Python is a programming language.",
        "FastAPI is a Python web framework.",
    ]

    class FakeClient:
        points = None

        def collection_exists(self, _name):
            return True

        def upsert(self, *, points, **_kwargs):
            self.points = points

    client = FakeClient()
    monkeypatch.setattr(
        "app.services.qdrant_service.get_qdrant_client", lambda: client
    )
    embeddings = [[0.1] * 384, [0.2] * 384]

    stored_count = store_chunks(
        chunks=chunks,
        embeddings=embeddings,
        document_id=str(uuid4()),
        filename="test.txt",
    )

    assert stored_count == 2
    assert len(client.points) == 2
    assert client.points[0].payload["text"] == chunks[0]