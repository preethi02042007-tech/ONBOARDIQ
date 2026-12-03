from sentence_transformers import SentenceTransformer


# Lightweight embedding model suitable for CPU usage
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None


def get_model():
    """Load the embedding model only when required."""
    global _model

    if _model is None:
        print("Loading embedding model...")
        _model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )
        print("Embedding model loaded successfully.")

    return _model


def generate_embeddings(texts):
    """
    Convert a list of text strings into numerical embeddings.

    Returns a list of embedding vectors.
    """
    if not texts:
        return []

    if isinstance(texts, str):
        texts = [texts]

    model = get_model()

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return embeddings.tolist()


if __name__ == "__main__":
    sample_texts = [
        "Employees are entitled to annual leave.",
        "The company provides medical insurance.",
        "Leave requests require manager approval."
    ]

    print("\nONBOARDIQ EMBEDDING TEST")
    print("-" * 40)

    vectors = generate_embeddings(sample_texts)

    print("Number of texts:", len(vectors))
    print("Embedding dimensions:", len(vectors[0]))
    print("First vector sample:", vectors[0][:5])

    print("\nEMBEDDINGS WORKING SUCCESSFULLY")