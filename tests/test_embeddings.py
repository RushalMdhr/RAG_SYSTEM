from app.services.embedding_service import generate_embeddings

def test_embedding_generation():
    texts = [
        "What is artificial intelligence?",
        "Explain machine learning."
    ]

    embeddings = generate_embeddings(texts)

    assert len(embeddings) == 2
    assert len(embeddings[0]) == 384
    assert len(embeddings[1]) == 384