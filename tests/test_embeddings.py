from app.services.embedding_service import generate_embeddings


class FakeEmbeddings:
    def tolist(self) -> list[list[float]]:
        return [[0.1] * 384, [0.2] * 384]


class FakeModel:
    def encode(self, texts, **_kwargs):
        return FakeEmbeddings()


def test_embedding_generation(monkeypatch):
    monkeypatch.setattr(
        "app.services.embedding_service.get_embedding_model",
        lambda: FakeModel(),
    )
    texts = [
        "What is artificial intelligence?",
        "Explain machine learning."
    ]

    embeddings = generate_embeddings(texts)

    assert len(embeddings) == 2
    assert len(embeddings[0]) == 384
    assert len(embeddings[1]) == 384