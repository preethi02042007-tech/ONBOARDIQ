
import unittest
from unittest.mock import patch

from rag.vector_store import (
    add_documents,
    search_documents,
    get_document_count,
)


class TestVectorStore(unittest.TestCase):

    def setUp(self):
        self.sample_chunks = [
            {
                "chunk_id": 0,
                "text": "Employee wellbeing policy",
                "page": 5,
            },
            {
                "chunk_id": 1,
                "text": "Employee learning policy",
                "page": 8,
            },
        ]

        self.sample_embeddings = [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
        ]

    @patch("rag.vector_store.collection")
    def test_add_documents_empty_chunks(self, mock_collection):
        result = add_documents([], [], "company.pdf")

        self.assertEqual(result, 0)
        mock_collection.upsert.assert_not_called()

    @patch("rag.vector_store.collection")
    def test_add_documents_mismatched_lengths(self, mock_collection):
        with self.assertRaises(ValueError):
            add_documents(
                self.sample_chunks,
                self.sample_embeddings[:1],
                "company.pdf",
            )

        mock_collection.upsert.assert_not_called()

    @patch("rag.vector_store.collection")
    def test_add_documents_upserts_metadata(self, mock_collection):
        result = add_documents(
            self.sample_chunks,
            self.sample_embeddings,
            "company.pdf",
        )

        self.assertEqual(result, 2)
        mock_collection.upsert.assert_called_once()

        call_args = mock_collection.upsert.call_args.kwargs

        self.assertEqual(len(call_args["ids"]), 2)
        self.assertEqual(len(call_args["documents"]), 2)
        self.assertEqual(len(call_args["embeddings"]), 2)

        self.assertEqual(
            call_args["metadatas"][0]["source"],
            "company.pdf",
        )
        self.assertEqual(
            call_args["metadatas"][0]["page"],
            5,
        )
        self.assertEqual(
            call_args["metadatas"][0]["chunk_id"],
            0,
        )

    @patch("rag.vector_store.collection")
    def test_search_documents_empty_embedding(self, mock_collection):
        result = search_documents([])

        self.assertEqual(result, [])
        mock_collection.query.assert_not_called()

    @patch("rag.vector_store.collection")
    def test_search_documents_returns_mapped_results(
        self, mock_collection
    ):
        mock_collection.count.return_value = 10

        mock_collection.query.return_value = {
            "documents": [["Employee wellbeing policy"]],
            "metadatas": [[
                {
                    "page": 5,
                    "source": "company.pdf",
                    "chunk_id": 0,
                }
            ]],
            "distances": [[0.25]],
        }

        result = search_documents([0.1, 0.2, 0.3])

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["text"],
            "Employee wellbeing policy",
        )
        self.assertEqual(result[0]["distance"], 0.25)
        self.assertEqual(result[0]["metadata"]["page"], 5)
        self.assertEqual(
            result[0]["metadata"]["source"],
            "company.pdf",
        )

    @patch("rag.vector_store.collection")
    def test_search_documents_limits_top_k_to_count(
        self, mock_collection
    ):
        mock_collection.count.return_value = 2

        mock_collection.query.return_value = {
            "documents": [["Text one", "Text two"]],
            "metadatas": [[
                {"page": 1, "source": "company.pdf", "chunk_id": 0},
                {"page": 2, "source": "company.pdf", "chunk_id": 1},
            ]],
            "distances": [[0.1, 0.2]],
        }

        result = search_documents(
            [0.1, 0.2, 0.3],
            top_k=10,
        )

        self.assertEqual(len(result), 2)

        call_args = mock_collection.query.call_args.kwargs

        self.assertEqual(call_args["n_results"], 2)

    @patch("rag.vector_store.collection")
    def test_get_document_count(self, mock_collection):
        mock_collection.count.return_value = 639

        result = get_document_count()

        self.assertEqual(result, 639)
        mock_collection.count.assert_called_once()


if __name__ == "__main__":
    unittest.main()
