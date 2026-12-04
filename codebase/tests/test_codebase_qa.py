
import unittest
from unittest.mock import patch

from codebase.codebase_qa import ask_codebase_question


class TestCodebaseQA(unittest.TestCase):

    @patch("codebase.codebase_qa.generate_response")
    @patch("codebase.codebase_qa.build_project_context")
    def test_answers_project_question(
        self,
        mock_context,
        mock_generate,
    ):
        mock_context.return_value = {
            "project_name": "sample_project",
            "context": "PROJECT NAME: sample_project\n"
                       "FILE: main.py\n"
                       "def greet(): return 'Hello'",
            "context_characters": 100,
            "truncated": False,
            "total_source_files": 1,
            "total_project_files": 2,
            "languages": {"Python": 1},
            "readme_description": "A sample project.",
        }

        mock_generate.return_value = (
            "The project contains a Python greeting function."
        )

        result = ask_codebase_question(
            "sample_project",
            "What does this project do?",
        )

        self.assertEqual(
            result["answer"],
            "The project contains a Python greeting function.",
        )

        self.assertEqual(
            result["project_name"],
            "sample_project",
        )

        mock_generate.assert_called_once()

    @patch("codebase.codebase_qa.generate_response")
    @patch("codebase.codebase_qa.build_project_context")
    def test_passes_project_context_to_gemini(
        self,
        mock_context,
        mock_generate,
    ):
        mock_context.return_value = {
            "project_name": "demo",
            "context": "PROJECT NAME: demo",
            "context_characters": 18,
            "truncated": False,
            "total_source_files": 1,
            "total_project_files": 1,
            "languages": {"Python": 1},
            "readme_description": "Demo project.",
        }

        mock_generate.return_value = "Demo answer."

        ask_codebase_question(
            "demo",
            "Explain this project.",
        )

        prompt = mock_generate.call_args.args[0]

        self.assertIn("PROJECT NAME: demo", prompt)
        self.assertIn("Explain this project.", prompt)

    @patch("codebase.codebase_qa.generate_response")
    @patch("codebase.codebase_qa.build_project_context")
    def test_returns_question(
        self,
        mock_context,
        mock_generate,
    ):
        mock_context.return_value = {
            "project_name": "demo",
            "context": "Demo context",
            "context_characters": 12,
            "truncated": False,
            "total_source_files": 1,
            "total_project_files": 1,
            "languages": {"Python": 1},
            "readme_description": "Demo",
        }

        mock_generate.return_value = "Answer."

        result = ask_codebase_question(
            "demo",
            "Where is the main file?",
        )

        self.assertEqual(
            result["question"],
            "Where is the main file?",
        )

    def test_rejects_empty_question(self):
        with self.assertRaises(ValueError):
            ask_codebase_question(
                "sample_project",
                "",
            )

    def test_rejects_whitespace_question(self):
        with self.assertRaises(ValueError):
            ask_codebase_question(
                "sample_project",
                "   ",
            )


if __name__ == "__main__":
    unittest.main()
