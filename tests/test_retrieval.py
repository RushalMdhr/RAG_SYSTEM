from app.services.retrieval_service import retrieve_chunks


def test_retrieve_chunks():
    results = retrieve_chunks(
        query="What are the different response modes?"
    )

    assert len(results) > 0
    assert "text" in results[0]
    assert "similarity_score" in results[0]