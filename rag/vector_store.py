import chromadb
from pathlib import Path


# Store the database in the project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "chroma_db"

# Persistent ChromaDB client
client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

# Create or access the policy collection
collection = client.get_or_create_collection(
    name="company_policies",
    metadata={"hnsw:space": "cosine"}
)


def add_documents(chunks, embeddings, source_name):
    """Store document chunks and their embeddings."""

    if not chunks:
        return 0

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match."
        )

    ids = []
    documents = []
    metadatas = []

    for index, chunk in enumerate(chunks):
        ids.append(
            f"{source_name}_{chunk['page']}_{chunk['chunk_id']}"
        )

        documents.append(chunk["text"])

        metadatas.append({
            "source": source_name,
            "page": chunk["page"],
            "chunk_id": chunk["chunk_id"]
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(ids)


def search_documents(query_embedding, top_k=3):
    """Retrieve the most relevant policy chunks."""

    if not query_embedding:
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    retrieved = []

    if results["documents"]:
        for index, document in enumerate(results["documents"][0]):
            retrieved.append({
                "text": document,
                "metadata": results["metadatas"][0][index],
                "distance": results["distances"][0][index]
            })

    return retrieved


def get_document_count():
    """Return the number of stored chunks."""
    return collection.count()


if __name__ == "__main__":
    print("ONBOARDIQ VECTOR STORE TEST")
    print("-" * 40)
    print("Database location:", DB_PATH)
    print("Collection:", collection.name)
    print("Stored document chunks:", get_document_count())
    print("\nVECTOR STORE WORKING SUCCESSFULLY")