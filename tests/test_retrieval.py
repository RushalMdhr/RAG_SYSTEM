from app.services.retrieval_service import retrieve_chunks


def test_retrieve_chunks(monkeypatch):
    class Point:
        payload = {
            "text": "A relevant chunk.",
            "filename": "source.txt",
            "document_id": "doc-1",
            "chunk_index": 0,
        }
        score = 0.9

    class SearchResult:
        points = [Point()]

    class FakeClient:
        def query_points(self, **kwargs):
            self.kwargs = kwargs
            return SearchResult()

    client = FakeClient()
    monkeypatch.setattr(
        "app.services.retrieval_service.generate_query_embedding",
        lambda _query: [0.1] * 384,
    )
    monkeypatch.setattr(
        "app.services.retrieval_service.QdrantClient",
        lambda **_kwargs: client,
    )

    results = retrieve_chunks(
        query="What are the different response modes?",
        document_id="doc-1",
    )

    assert len(results) == 1
    assert results[0]["text"] == "A relevant chunk."
    assert results[0]["similarity_score"] == 0.9
    assert client.kwargs["query_filter"]["must"][0]["match"]["value"] == "doc-1"