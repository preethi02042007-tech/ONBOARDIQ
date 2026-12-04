
from rag.embeddings import generate_embeddings
from rag.vector_store import search_documents, get_document_count
from rag.rag_pipeline import MAX_DISTANCE


EVALUATION_QUESTIONS = [
    {
        "question": "What employee wellbeing initiatives does Wipro describe?",
        "expected_topics": ["wellbeing", "health", "employee"]
    },
    {
        "question": "What does Wipro report about employee learning and development?",
        "expected_topics": ["learning", "training", "development"]
    },
    {
        "question": "What does Wipro disclose about diversity and inclusion?",
        "expected_topics": ["diversity", "inclusion", "gender"]
    },
    {
        "question": "What is Wipro's exact monthly salary for a fresher software engineer?",
        "expected_topics": ["salary", "fresher", "compensation"]
    },
    {
        "question": "What is the company's official password reset procedure?",
        "expected_topics": ["password", "reset", "security"]
    }
]


def evaluate_retrieval():
    print("=" * 65)
    print("       ONBOARDIQ - REAL RETRIEVAL QUALITY EVALUATION")
    print("=" * 65)

    document_count = get_document_count()

    print("\nStored document chunks:", document_count)
    print("Relevance threshold:", MAX_DISTANCE)

    if document_count == 0:
        print("\nERROR: No documents found in ChromaDB.")
        print("Please ingest the Wipro PDF first.")
        return

    for index, item in enumerate(EVALUATION_QUESTIONS, start=1):

        question = item["question"]

        print("\n" + "=" * 65)
        print(f"QUESTION {index}: {question}")
        print("=" * 65)

        # Generate an embedding for the question
        query_embedding = generate_embeddings([question])[0]

        # Retrieve the five closest document chunks
        results = search_documents(
            query_embedding,
            top_k=5
        )

        relevant_count = 0

        if not results:
            print("No results retrieved.")
            continue

        for rank, result in enumerate(results, start=1):

            distance = result["distance"]
            metadata = result["metadata"]
            text = result["text"]

            is_relevant = distance <= MAX_DISTANCE

            if is_relevant:
                relevant_count += 1

            status = "WITHIN THRESHOLD" if is_relevant else "ABOVE THRESHOLD"

            print(f"\nResult {rank}: {status}")
            print(f"Source: {metadata['source']}")
            print(f"Page: {metadata['page']}")
            print(f"Distance: {distance:.4f}")
            print("Retrieved text:")
            print(text[:500].replace("\n", " "))

        print("\nRETRIEVAL SUMMARY")
        print(f"Results retrieved: {len(results)}")
        print(f"Within relevance threshold: {relevant_count}")

        if relevant_count == 0:
            print("Evaluation: REVIEW - No result passed the threshold.")
        else:
            print("Evaluation: REVIEW THE RETRIEVED TEXT FOR RELEVANCE.")

    print("\n" + "=" * 65)
    print("       RETRIEVAL EVALUATION COMPLETED")
    print("=" * 65)
    print("Note: Similarity scores alone do not prove correctness.")
    print("Manually verify the retrieved passages against each question.")


if __name__ == "__main__":
    evaluate_retrieval()
