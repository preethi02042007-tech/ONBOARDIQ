
import unittest

from rag.chunker import chunk_documents


class TestChunker(unittest.TestCase):

    def test_empty_input(self):
        result = chunk_documents([])
        self.assertEqual(result, [])

    def test_short_text(self):
        pages = [
            {"page": 1, "text": "Employee onboarding policy."}
        ]

        result = chunk_documents(pages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["page"], 1)
        self.assertIn("Employee onboarding policy", result[0]["text"])

    def test_long_text_creates_multiple_chunks(self):
        pages = [
            {"page": 1, "text": "Employee policy information. " * 100}
        ]

        result = chunk_documents(
            pages,
            chunk_size=100,
            overlap=20
        )

        self.assertGreater(len(result), 1)

    def test_chunk_ids_are_sequential(self):
        pages = [
            {"page": 1, "text": "Policy information. " * 50}
        ]

        result = chunk_documents(
            pages,
            chunk_size=100,
            overlap=20
        )

        ids = [chunk["chunk_id"] for chunk in result]

        self.assertEqual(ids, list(range(len(result))))

    def test_page_numbers_are_preserved(self):
        pages = [
            {"page": 1, "text": "First page policy. " * 20},
            {"page": 2, "text": "Second page policy. " * 20}
        ]

        result = chunk_documents(
            pages,
            chunk_size=100,
            overlap=20
        )

        page_numbers = {chunk["page"] for chunk in result}

        self.assertEqual(page_numbers, {1, 2})

    def test_invalid_chunk_size(self):
        with self.assertRaises(ValueError):
            chunk_documents([], chunk_size=0)

    def test_invalid_overlap(self):
        with self.assertRaises(ValueError):
            chunk_documents([], chunk_size=100, overlap=100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
