
def chunk_documents(pages, chunk_size=800, overlap=150):
    """
    Split extracted PDF pages into smaller text chunks.

    Args:
        pages: List of dictionaries containing page and text.
        chunk_size: Maximum approximate characters per chunk.
        overlap: Number of overlapping characters.

    Returns:
        List of text chunks with source page information.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    chunks = []
    chunk_id = 0

    for page_data in pages:
        text = page_data["text"]
        page_number = page_data["page"]

        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Prefer ending at a word boundary
            if end < len(text):
                boundary = text.rfind(" ", start, end)

                if boundary > start:
                    end = boundary

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": chunk_id,
                    "text": chunk_text,
                    "page": page_number
                })

                chunk_id += 1

            if end >= len(text):
                break

            start = max(start + 1, end - overlap)

    return chunks


if __name__ == "__main__":
    sample_pages = [
        {
            "page": 1,
            "text": (
                "Employees are entitled to paid annual leave. "
                "All leave requests must be approved by the manager. "
            ) * 30
        }
    ]

    result = chunk_documents(
        sample_pages,
        chunk_size=100,
        overlap=20
    )

    print("TEXT CHUNKER TEST")
    print("-" * 40)
    print("Total chunks:", len(result))
    print("First chunk:", result[0]["text"])
    print("Source page:", result[0]["page"])
    print("CHUNKER WORKING SUCCESSFULLY")
