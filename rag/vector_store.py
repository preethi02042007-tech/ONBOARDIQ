
import os
import chromadb
from pathlib import Path

# ==========================================================
# DATABASE LOCATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIRECTORY = Path(
    os.getenv("RAILWAY_VOLUME_MOUNT_PATH", str(PROJECT_ROOT))
)

DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIRECTORY / "chroma_db"

# ==========================================================
# PERSISTENT CHROMADB CLIENT
# ==========================================================

client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

# ==========================================================
# POLICY COLLECTION
# ==========================================================

collection = client.get_or_create_collection(
    name="company_policies",
    metadata={"hnsw:space": "cosine"}
)

# ==========================================================
# ADD DOCUMENTS
# ==========================================================

def add_documents(chunks, embeddings, source):
    if not chunks:
        return 0

    if len(chunks) != len(embeddings):
        raise ValueError(
            "The number of chunks and embeddings must match."
        )

    ids = []
    documents = []
    metadata_list = []

    for index, chunk in enumerate(chunks):
        chunk_id = chunk.get("chunk_id", index)

        ids.append(f"{source}_{chunk_id}")
        documents.append(chunk["text"])

        metadata_list.append({
            "source": source,
            "page": chunk.get("page", 0),
            "chunk_id": chunk_id,
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadata_list,
    )

    return len(chunks)


# ==========================================================
# SEARCH DOCUMENTS
# ==========================================================

def search_documents(query_embedding, top_k=5):
    if not query_embedding:
        return []

    document_count = collection.count()

    if document_count == 0:
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, document_count),
    )

    mapped_results = []

    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]
    distances = results.get("distances") or [[]]

    result_documents = documents[0] if documents else []
    result_metadatas = metadatas[0] if metadatas else []
    result_distances = distances[0] if distances else []

    for document, metadata, distance in zip(
        result_documents,
        result_metadatas,
        result_distances,
    ):
        mapped_results.append({
            "text": document,
            "metadata": metadata or {},
            "distance": distance,
        })

    return mapped_results


# ==========================================================
# DOCUMENT COUNT
# ==========================================================

def get_document_count():
    return collection.count()


# ==========================================================
# LOCAL TEST
# ==========================================================

if __name__ == "__main__":
    print("ChromaDB path:", DB_PATH)
    print("Policy document count:", get_document_count())
    print("ChromaDB connection successful")
