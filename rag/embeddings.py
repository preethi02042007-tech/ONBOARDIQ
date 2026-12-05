
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None


def get_model():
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
    """Generate normalized embeddings with visible progress."""

    if not texts:
        return []

    if isinstance(texts, str):
        texts = [texts]

    model = get_model()

    print(f"Generating embeddings for {len(texts)} text chunks...")

    embeddings = model.encode(
        texts,
        batch_size=32,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    print("Embedding generation completed.")

    return embeddings.tolist()


if __name__ == "__main__":
    sample_texts = [
        "Employees are entitled to annual leave.",
        "The company provides medical insurance.",
        "Leave requests require manager approval."
    ]

    vectors = generate_embeddings(sample_texts)

    print("Number of texts:", len(vectors))
    print("Embedding dimensions:", len(vectors[0]))
    print("EMBEDDINGS WORKING SUCCESSFULLY")
