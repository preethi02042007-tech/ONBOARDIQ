
_model = None

# Placeholder allows tests to mock the model without importing PyTorch.
# The actual SentenceTransformer package is imported only when needed.
SentenceTransformer = None

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def get_model():
    global _model

    if _model is None:
        global SentenceTransformer

        print("Loading embedding model...")

        if SentenceTransformer is None:
            from sentence_transformers import SentenceTransformer as Model

            SentenceTransformer = Model

        _model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        print("Embedding model loaded successfully.")

    return _model


def generate_embeddings(texts):
    if not texts:
        return []

    if isinstance(texts, str):
        texts = [texts]

    model = get_model()

    print(f"Generating embeddings for {len(texts)} text chunks...")

    embeddings = model.encode(
        texts,
        batch_size=8,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    print("Embedding generation completed.")

    return embeddings.tolist()
