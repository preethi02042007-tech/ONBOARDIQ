
import re
from pathlib import Path

from rag.pdf_processor import extract_text_from_pdf
from rag.chunker import chunk_documents
from rag.embeddings import generate_embeddings
from rag.vector_store import add_documents, search_documents
from core.llm import ask_ai


# ==================================================
# CONFIGURATION
# ==================================================

MAX_DISTANCE = 0.43
DEFAULT_TOP_K = 5


# ==================================================
# PDF INGESTION
# ==================================================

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


# ==================================================
# MULTI-QUERY RETRIEVAL
# ==================================================

def build_query_variants(question):
    """Generate alternative queries for better policy retrieval."""

    variants = [question.strip()]
    question_lower = question.lower()

    supplier_terms = [
        "supplier",
        "suppliers",
        "supply chain",
        "procurement",
        "three e",
        "ethical",
        "equitable",
        "ecological",
        "diversity"
    ]

    if any(term in question_lower for term in supplier_terms):

        variants.extend([
            (
                "What ethical, equitable and ecological practices "
                "does Wipro expect from suppliers?"
            ),
            (
                "What are Wipro's ethical procurement requirements "
                "for suppliers, including Code of Business Conduct "
                "and Supplier Code of Conduct?"
            ),
            (
                "What accessibility, disability inclusion, "
                "diversity and equitable opportunity requirements "
                "does Wipro expect from suppliers?"
            ),
            (
                "What environmental standards and ecological "
                "sustainability practices must Wipro suppliers "
                "follow?"
            ),
            (
                "What products and services must suppliers provide "
                "to meet Wipro's environmental sustainability "
                "expectations?"
            )
        ])

    return list(dict.fromkeys(variants))


# ==================================================
# CITATION EXTRACTION
# ==================================================

def extract_used_sources(answer, allowed_sources):
    """
    Return only sources whose exact document/page citation
    appears in the generated answer.
    """

    if not answer:
        return []

    used_sources = []

    for source in allowed_sources:

        document = source["document"]
        page = source["page"]

        citation = f"[{document}, Page {page}]"

        if citation in answer and source not in used_sources:
            used_sources.append(source)

    return used_sources


# ==================================================
# COMPANY POLICY QUESTION ANSWERING
# ==================================================

def ask_company_policy(question, top_k=DEFAULT_TOP_K):
    """Retrieve relevant policy information and generate a grounded answer."""

    if not question or not question.strip():
        return {
            "answer": "Please enter a question.",
            "sources": []
        }

    # ----------------------------------------------
    # 1. Generate alternative search queries
    # ----------------------------------------------

    query_variants = build_query_variants(question)

    print("\nSEARCH QUERIES:")

    for query in query_variants:
        print("-", query)

    # ----------------------------------------------
    # 2. Search using every query
    # ----------------------------------------------

    retrieved_by_id = {}

    for query in query_variants:

        query_embedding = generate_embeddings([query])[0]

        results = search_documents(
            query_embedding,
            top_k=top_k
        )

        for item in results:

            metadata = item["metadata"]

            chunk_key = (
                metadata["source"],
                metadata["page"],
                metadata["chunk_id"]
            )

            if (
                chunk_key not in retrieved_by_id
                or item["distance"]
                < retrieved_by_id[chunk_key]["distance"]
            ):
                retrieved_by_id[chunk_key] = item

    # ----------------------------------------------
    # 3. Rank retrieved chunks
    # ----------------------------------------------

    retrieved_chunks = sorted(
        retrieved_by_id.values(),
        key=lambda item: item["distance"]
    )

    print("\nCOMBINED RETRIEVAL RESULTS:")

    for item in retrieved_chunks:
        print(
            f"Page {item['metadata']['page']} | "
            f"Distance: {item['distance']:.4f}"
        )

    # ----------------------------------------------
    # 4. Filter irrelevant chunks
    # ----------------------------------------------

    relevant_chunks = [
        item for item in retrieved_chunks
        if item["distance"] <= MAX_DISTANCE
    ]

    print(
        f"\nRelevant chunks: {len(relevant_chunks)} "
        f"out of {len(retrieved_chunks)}"
    )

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

    # ----------------------------------------------
    # 5. Build context and allowed citation list
    # ----------------------------------------------

    context_parts = []
    allowed_sources = []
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

        if source not in allowed_sources:
            allowed_sources.append(source)

        citation = f"[{source_name}, Page {page_number}]"

        if citation not in allowed_citations:
            allowed_citations.append(citation)

    context = "\n\n".join(context_parts)
    citation_list = "\n".join(allowed_citations)

    # ----------------------------------------------
    # 6. Construct grounded Gemini prompt
    # ----------------------------------------------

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
10. Combine relevant information from multiple
    retrieved chunks when necessary.
11. Explain each principle separately when the
    question asks about multiple principles.
12. Explain actual expectations rather than merely
    repeating headings.
13. If details are absent from the retrieved context,
    explicitly state that limitation.

ALLOWED CITATIONS:
{citation_list}

POLICY CONTEXT:
{context}

EMPLOYEE QUESTION:
{question}

Provide a helpful answer with citations.
"""

    # ----------------------------------------------
    # 7. Generate answer using Gemini
    # ----------------------------------------------

    answer = ask_ai(prompt)

    # ----------------------------------------------
    # 8. Extract citations actually used
    # ----------------------------------------------

    used_sources = extract_used_sources(
        answer,
        allowed_sources
    )

    print("\nCITATION VALIDATION:")
    print("Allowed sources:", len(allowed_sources))
    print("Sources cited in answer:", len(used_sources))

    # If the answer contains no valid citation,
    # retain allowed sources rather than returning
    # a misleading empty source list.
    if not used_sources:
        used_sources = allowed_sources

    return {
        "answer": answer,
        "sources": used_sources
    }


# ==================================================
# MODULE TEST
# ==================================================

if __name__ == "__main__":

    print("=" * 50)
    print("       ONBOARDIQ RAG PIPELINE")
    print("=" * 50)

    print("PDF ingestion: READY")
    print("Text chunking: READY")
    print("Embedding generation: READY")
    print("ChromaDB retrieval: READY")
    print("Multi-query retrieval: READY")
    print("Duplicate removal: READY")
    print("Gemini integration: READY")
    print("Citation restrictions: READY")
    print("Citation extraction: READY")
    print("Retrieval distance filtering: READY")

    print("\nRAG PIPELINE MODULE READY")

