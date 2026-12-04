
from rag.embeddings import generate_embeddings
from rag.vector_store import search_documents
from rag.rag_pipeline import MAX_DISTANCE


QUERY_VARIANTS = [
    "What does Wipro report about employee learning and development?",

    "How does Wipro support employee learning, skill development, "
    "leadership development, and career growth?",

    "What employee training, learning and development programs "
    "does Wipro provide?",

    "Describe Wipro's employee training and development initiatives, "
    "including leadership and technology skills."
]


def evaluate_query_variants():

    print("=" * 70)
    print("ONBOARDIQ - QUERY VARIANT RETRIEVAL TEST")
    print("=" * 70)

    print("Relevance threshold:", MAX_DISTANCE)

    for index, question in enumerate(QUERY_VARIANTS, start=1):

        print("\n" + "=" * 70)
        print(f"QUERY {index}: {question}")
        print("=" * 70)

        query_embedding = generate_embeddings([question])[0]

        results = search_documents(query_embedding, top_k=5)

        if not results:
            print("No results found.")
            continue

        for rank, result in enumerate(results, start=1):

            distance = result["distance"]
            metadata = result["metadata"]
            text = result["text"]

            status = (
                "WITHIN THRESHOLD"
                if distance <= MAX_DISTANCE
                else "ABOVE THRESHOLD"
            )

            print(f"\nRank: {rank}")
            print(f"Status: {status}")
            print(f"Page: {metadata['page']}")
            print(f"Distance: {distance:.4f}")
            print("Retrieved text:")
            print(text[:350].replace("\n", " "))

    print("\n" + "=" * 70)
    print("QUERY VARIANT TEST COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    evaluate_query_variants()
