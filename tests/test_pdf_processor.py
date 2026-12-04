
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from rag.pdf_processor import extract_text_from_pdf


class TestPDFProcessor(unittest.TestCase):

    @patch("rag.pdf_processor.PdfReader")
    def test_reads_pdf_from_file_path(self, mock_reader):
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Employee policy information."

        mock_reader.return_value.pages = [mock_page]

        result = extract_text_from_pdf("sample.pdf")

        mock_reader.assert_called_once_with("sample.pdf")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["page"], 1)
        self.assertEqual(
            result[0]["text"],
            "Employee policy information."
        )

    @patch("rag.pdf_processor.PdfReader")
    def test_reads_pdf_from_path_object(self, mock_reader):
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Policy content."

        mock_reader.return_value.pages = [mock_page]

        result = extract_text_from_pdf(Path("sample.pdf"))

        mock_reader.assert_called_once_with("sample.pdf")
        self.assertEqual(result[0]["text"], "Policy content.")

    @patch("rag.pdf_processor.PdfReader")
    def test_uploaded_file_is_rewound(self, mock_reader):
        uploaded_file = MagicMock()

        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Uploaded policy."

        mock_reader.return_value.pages = [mock_page]

        result = extract_text_from_pdf(uploaded_file)

        uploaded_file.seek.assert_called_once_with(0)
        mock_reader.assert_called_once_with(uploaded_file)
        self.assertEqual(result[0]["text"], "Uploaded policy.")

    @patch("rag.pdf_processor.PdfReader")
    def test_blank_pages_are_skipped_and_page_numbers_preserved(
        self, mock_reader
    ):
        page1 = MagicMock()
        page1.extract_text.return_value = "First page."

        page2 = MagicMock()
        page2.extract_text.return_value = "   "

        page3 = MagicMock()
        page3.extract_text.return_value = "Third page."

        mock_reader.return_value.pages = [page1, page2, page3]

        result = extract_text_from_pdf("sample.pdf")

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["page"], 1)
        self.assertEqual(result[1]["page"], 3)

    @patch("rag.pdf_processor.PdfReader")
    def test_no_readable_text_raises_value_error(self, mock_reader):
        page = MagicMock()
        page.extract_text.return_value = ""

        mock_reader.return_value.pages = [page]

        with self.assertRaisesRegex(ValueError, "No readable text found"):
            extract_text_from_pdf("empty.pdf")

    @patch("rag.pdf_processor.PdfReader")
    def test_pdf_reader_error_is_wrapped(self, mock_reader):
        mock_reader.side_effect = Exception("Invalid PDF")

        with self.assertRaisesRegex(ValueError, "Could not process PDF"):
            extract_text_from_pdf("broken.pdf")


if __name__ == "__main__":
    unittest.main(verbosity=2)
