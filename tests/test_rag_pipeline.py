
import unittest
from unittest.mock import patch

from rag import rag_pipeline


class TestRAGPipeline(unittest.TestCase):

    @patch("rag.rag_pipeline.add_documents")
    @patch("rag.rag_pipeline.generate_embeddings")
    @patch("rag.rag_pipeline.chunk_documents")
    @patch("rag.rag_pipeline.extract_text_from_pdf")
    def test_ingest_policy_pdf(
        self,
        mock_extract,
        mock_chunk,
        mock_embeddings,
        mock_add
    ):
        mock_extract.return_value = [
            {"page": 1, "text": "Annual leave policy"}
        ]

        mock_chunk.return_value = [
            {
                "chunk_id": 0,
                "page": 1,
                "text": "Annual leave policy"
            }
        ]

        mock_embeddings.return_value = [[0.1, 0.2, 0.3]]
        mock_add.return_value = 1

        result = rag_pipeline.ingest_policy_pdf(
            "company.pdf"
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["source"], "company.pdf")
        self.assertEqual(result["pages_processed"], 1)
        self.assertEqual(result["chunks_created"], 1)
        self.assertEqual(result["chunks_stored"], 1)

        mock_extract.assert_called_once_with("company.pdf")
        mock_add.assert_called_once()

    @patch("rag.rag_pipeline.extract_text_from_pdf")
    @patch("rag.rag_pipeline.chunk_documents")
    def test_ingestion_rejects_empty_chunks(
        self,
        mock_chunk,
        mock_extract
    ):
        mock_extract.return_value = [
            {"page": 1, "text": "Some policy"}
        ]

        mock_chunk.return_value = []

        with self.assertRaisesRegex(
            ValueError, "No text chunks"
        ):
            rag_pipeline.ingest_policy_pdf("company.pdf")

    def test_empty_question_returns_prompt_message(self):
        result = rag_pipeline.ask_company_policy("")

        self.assertEqual(
            result["answer"],
            "Please enter a question."
        )
        self.assertEqual(result["sources"], [])

    @patch("rag.rag_pipeline.ask_ai")
    @patch("rag.rag_pipeline.search_documents")
    @patch("rag.rag_pipeline.generate_embeddings")
    def test_relevant_question_generates_answer(
        self,
        mock_embeddings,
        mock_search,
        mock_ai
    ):
        mock_embeddings.return_value = [[0.1, 0.2, 0.3]]

        mock_search.return_value = [
            {
                "text": "Employees receive annual leave.",
                "metadata": {
                    "source": "company.pdf",
                    "page": 5,
                    "chunk_id": 0
                },
                "distance": 0.20
            }
        ]

        mock_ai.return_value = (
            "Employees receive annual leave "
            "[company.pdf, Page 5]."
        )

        result = rag_pipeline.ask_company_policy(
            "What is the annual leave policy?"
        )

        self.assertIn("annual leave", result["answer"].lower())

        self.assertEqual(
            result["sources"],
            [{"document": "company.pdf", "page": 5}]
        )

        mock_ai.assert_called_once()

    @patch("rag.rag_pipeline.ask_ai")
    @patch("rag.rag_pipeline.search_documents")
    @patch("rag.rag_pipeline.generate_embeddings")
    def test_irrelevant_question_is_rejected(
        self,
        mock_embeddings,
        mock_search,
        mock_ai
    ):
        mock_embeddings.return_value = [[0.1, 0.2, 0.3]]

        mock_search.return_value = [
            {
                "text": "Annual leave information.",
                "metadata": {
                    "source": "company.pdf",
                    "page": 5,
                    "chunk_id": 0
                },
                "distance": 0.90
            }
        ]

        result = rag_pipeline.ask_company_policy(
            "What is the employee salary?"
        )

        self.assertIn(
            "do not contain",
            result["answer"].lower()
        )

        self.assertEqual(result["sources"], [])
        mock_ai.assert_not_called()

    @patch("rag.rag_pipeline.ask_ai")
    @patch("rag.rag_pipeline.search_documents")
    @patch("rag.rag_pipeline.generate_embeddings")
    def test_only_relevant_chunks_are_used(
        self,
        mock_embeddings,
        mock_search,
        mock_ai
    ):
        mock_embeddings.return_value = [[0.1, 0.2, 0.3]]

        mock_search.return_value = [
            {
                "text": "Relevant leave policy.",
                "metadata": {
                    "source": "company.pdf",
                    "page": 3,
                    "chunk_id": 0
                },
                "distance": 0.20
            },
            {
                "text": "Irrelevant salary information.",
                "metadata": {
                    "source": "company.pdf",
                    "page": 8,
                    "chunk_id": 1
                },
                "distance": 0.80
            }
        ]

        mock_ai.return_value = "Leave policy answer."

        rag_pipeline.ask_company_policy(
            "What is the leave policy?"
        )

        prompt = mock_ai.call_args[0][0]

        self.assertIn("Relevant leave policy.", prompt)
        self.assertNotIn(
            "Irrelevant salary information.",
            prompt
        )

    @patch("rag.rag_pipeline.ask_ai")
    @patch("rag.rag_pipeline.search_documents")
    @patch("rag.rag_pipeline.generate_embeddings")
    def test_duplicate_sources_are_removed(
        self,
        mock_embeddings,
        mock_search,
        mock_ai
    ):
        mock_embeddings.return_value = [[0.1, 0.2, 0.3]]

        mock_search.return_value = [
            {
                "text": "Leave policy section one.",
                "metadata": {
                    "source": "company.pdf",
                    "page": 5,
                    "chunk_id": 0
                },
                "distance": 0.10
            },
            {
                "text": "Leave policy section two.",
                "metadata": {
                    "source": "company.pdf",
                    "page": 5,
                    "chunk_id": 1
                },
                "distance": 0.20
            }
        ]

        mock_ai.return_value = "Leave policy answer."

        result = rag_pipeline.ask_company_policy(
            "Tell me about leave."
        )

        self.assertEqual(
            result["sources"],
            [{"document": "company.pdf", "page": 5}]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
