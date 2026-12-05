
import unittest
from unittest.mock import MagicMock, patch

from rag import embeddings


class TestEmbeddings(unittest.TestCase):

    def setUp(self):
        embeddings._model = None

    def tearDown(self):
        embeddings._model = None

    def test_empty_input_returns_empty_list(self):
        result = embeddings.generate_embeddings([])

        self.assertEqual(result, [])

    def test_string_input_is_converted_to_list(self):
        mock_model = MagicMock()
        mock_model.encode.return_value = MagicMock()
        mock_model.encode.return_value.tolist.return_value = [
            [0.1, 0.2, 0.3]
        ]

        with patch.object(embeddings, "get_model", return_value=mock_model):
            result = embeddings.generate_embeddings("Employee policy")

        self.assertEqual(result, [[0.1, 0.2, 0.3]])

        mock_model.encode.assert_called_once_with(
            ["Employee policy"],
            batch_size=8,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )

    def test_multiple_texts_generate_multiple_vectors(self):
        mock_model = MagicMock()
        mock_model.encode.return_value.tolist.return_value = [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6]
        ]

        with patch.object(embeddings, "get_model", return_value=mock_model):
            result = embeddings.generate_embeddings([
                "Annual leave policy",
                "Medical insurance policy"
            ])

        self.assertEqual(len(result), 2)
        self.assertEqual(len(result[0]), 3)
        self.assertEqual(len(result[1]), 3)

    def test_get_model_loads_model_only_once(self):
        with patch.object(
            embeddings,
            "SentenceTransformer"
        ) as mock_transformer:

            first_model = embeddings.get_model()
            second_model = embeddings.get_model()

            self.assertIs(first_model, second_model)

            mock_transformer.assert_called_once_with(
                embeddings.MODEL_NAME,
                device="cpu"
            )

    def test_embeddings_are_returned_as_lists(self):
        mock_model = MagicMock()
        mock_model.encode.return_value.tolist.return_value = [
            [0.7, 0.8, 0.9]
        ]

        with patch.object(embeddings, "get_model", return_value=mock_model):
            result = embeddings.generate_embeddings(["Test policy"])

        self.assertIsInstance(result, list)
        self.assertIsInstance(result[0], list)


if __name__ == "__main__":
    unittest.main(verbosity=2)

