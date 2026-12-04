from pathlib import Path

from rag.pdf_processor import extract_text_from_pdf
from rag.chunker import chunk_documents
from rag.embeddings import generate_embeddings
from rag.vector_store import add_documents, search_documents
from core.llm import ask_ai


# Initial experimental cosine-distance threshold
MAX_DISTANCE = 0.43


def ingest_policy_pdf(pdf_file, source_name=None):
    """Extract, chunk, embed and store a policy PDF."""

    if source_name is None:
        source_name = Path(
            getattr(pdf_file, "name", pdf_file)
        ).name

    print(f"Processing policy: {source_name}")

    pages = extract_text_from_pdf(pdf_file)
    chunks = chunk_documents(pages)

    if not chunks:
        raise ValueError("No text chunks were generated.")

    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    stored_count = add_documents(
        chunks,
        embeddings,
        source_name
    )

    return {
        "status": "success",
        "source": source_name,
        "pages_processed": len(pages),
        "chunks_created": len(chunks),
        "chunks_stored": stored_count
    }


def ask_company_policy(question, top_k=3):
    """Retrieve relevant policy information and generate a grounded answer."""

    if not question or not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": []
        }

    # 1. Generate question embedding
    query_embedding = generate_embeddings(
        [question.strip()]
    )[0]

    # 2. Retrieve candidate chunks
    retrieved_chunks = search_documents(
        query_embedding,
        top_k=top_k
    )

    # 3. Display retrieval distances
    print("\nRETRIEVAL DISTANCES:")

    for item in retrieved_chunks:
        print(
            f"Page {item['metadata']['page']} | "
            f"Distance: {item['distance']:.4f}"
        )

    # 4. Filter irrelevant chunks
    relevant_chunks = [
        item for item in retrieved_chunks
        if item["distance"] <= MAX_DISTANCE
    ]

    print(
        f"\nRelevant chunks: {len(relevant_chunks)} "
        f"out of {len(retrieved_chunks)}"
    )

    # 5. Reject questions without sufficiently relevant context
    if not relevant_chunks:
        return {
            "answer": (
                "The uploaded documents do not contain "
                "sufficiently relevant information to answer "
                "this question. Please upload the appropriate "
                "company policy document or contact HR."
            ),
            "sources": []
        }

    # 6. Build context and source list
    context_parts = []
    sources = []
    allowed_citations = []

    for item in relevant_chunks:
        metadata = item["metadata"]

        source_name = metadata["source"]
        page_number = metadata["page"]

        context_parts.append(
            f"Source: {source_name}\n"
            f"Page: {page_number}\n"
            f"Content: {item['text']}"
        )

        source = {
            "document": source_name,
            "page": page_number
        }

        if source not in sources:
            sources.append(source)

        citation = f"[{source_name}, Page {page_number}]"

        if citation not in allowed_citations:
            allowed_citations.append(citation)

    context = "\n\n".join(context_parts)
    citation_list = "\n".join(allowed_citations)

    # 7. Construct grounded Gemini prompt
    prompt = f"""
You are ONBOARDIQ, a corporate policy assistant.

Answer the employee's question using ONLY the
policy context provided below.

STRICT CITATION RULES:

1. Use only facts supported by the provided context.
2. Cite every important factual claim.
3. Use ONLY the exact document and page combinations
   listed under ALLOWED CITATIONS.
4. Never invent document names or page numbers.
5. Never cite a page outside ALLOWED CITATIONS.
6. If the context does not contain the answer,
   clearly say that the uploaded document does not
   provide enough information.
7. Do not guess or invent company policies.
8. Distinguish reported information from mandatory
   employee policies.
9. Keep the answer clear and easy to understand.

ALLOWED CITATIONS:
{citation_list}

POLICY CONTEXT:
{context}

EMPLOYEE QUESTION:
{question}

Provide a helpful answer with citations.
"""

    # 8. Generate answer using Gemini
    answer = ask_ai(prompt)

    return {
        "answer": answer,
        "sources": sources
    }


if __name__ == "__main__":

    print("=" * 50)
    print("       ONBOARDIQ RAG PIPELINE")
    print("=" * 50)

    print("PDF ingestion: READY")
    print("Text chunking: READY")
    print("Hugging Face embeddings: READY")
    print("ChromaDB retrieval: READY")
    print("Gemini integration: READY")
    print("Citation restrictions: READY")
    print("Retrieval distance filtering: READY")

    print("\nRAG PIPELINE MODULE READY")
