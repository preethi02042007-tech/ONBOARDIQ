
from pathlib import Path
from pypdf import PdfReader


def extract_text_from_pdf(pdf_file):
    """
    Extract text from a PDF file page by page.

    Accepts:
        - A PDF file path
        - A Streamlit UploadedFile object

    Returns:
        A list of dictionaries containing page number and text.
    """

    try:
        if isinstance(pdf_file, (str, Path)):
            reader = PdfReader(str(pdf_file))
        else:
            pdf_file.seek(0)
            reader = PdfReader(pdf_file)

        extracted_pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""

            if text.strip():
                extracted_pages.append({
                    "page": page_number,
                    "text": text.strip()
                })

        if not extracted_pages:
            raise ValueError(
                "No readable text found. "
                "This PDF may be scanned or image-based."
            )

        return extracted_pages

    except Exception as error:
        raise ValueError(
            f"Could not process PDF: {error}"
        ) from error


if __name__ == "__main__":
    print("PDF PROCESSOR MODULE READY")
    print("This module extracts text and page numbers from policy PDFs.")
