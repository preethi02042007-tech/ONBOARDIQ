
import tempfile
import unittest
from pathlib import Path

from codebase.context_builder import build_project_context


class TestContextBuilder(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project = Path(self.temp_dir.name) / "sample_project"
        self.project.mkdir()

        (self.project / "README.md").write_text(
            "# Sample Project\n"
            "\n"
            "A simple Python project for testing.\n"
            "\n"
            "## Installation\n"
            "Install dependencies using pip.\n"
            "\n"
            "## Usage\n"
            "Run python main.py.\n",
            encoding="utf-8",
        )

        (self.project / "main.py").write_text(
            "def greet():\n"
            "    return 'Hello World'\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_builds_project_context(self):
        result = build_project_context(self.project)

        self.assertIn("PROJECT NAME:", result["context"])
        self.assertIn("PROJECT STRUCTURE:", result["context"])

    def test_includes_readme_description(self):
        result = build_project_context(self.project)

        self.assertIn(
            "A simple Python project for testing.",
            result["context"],
        )

    def test_includes_readme_instructions(self):
        result = build_project_context(self.project)

        self.assertIn("Install dependencies", result["context"])
        self.assertIn("Run python main.py", result["context"])

    def test_includes_source_code(self):
        result = build_project_context(self.project)

        self.assertIn("def greet():", result["context"])
        self.assertIn("Hello World", result["context"])

    def test_returns_project_metadata(self):
        result = build_project_context(self.project)

        self.assertEqual(
            result["project_name"],
            "sample_project",
        )
        self.assertEqual(result["total_source_files"], 1)
        self.assertIn("Python", result["languages"])

    def test_reports_context_length(self):
        result = build_project_context(self.project)

        self.assertEqual(
            result["context_characters"],
            len(result["context"]),
        )

    def test_truncates_large_context(self):
        result = build_project_context(
            self.project,
            max_context_chars=100,
        )

        self.assertTrue(result["truncated"])
        self.assertEqual(result["context_characters"], 100)

    def test_does_not_truncate_small_context(self):
        result = build_project_context(
            self.project,
            max_context_chars=10000,
        )

        self.assertFalse(result["truncated"])

    def test_rejects_invalid_context_limit(self):
        with self.assertRaises(ValueError):
            build_project_context(
                self.project,
                max_context_chars=0,
            )

    def test_missing_project_raises_error(self):
        missing = self.project / "missing"

        with self.assertRaises(FileNotFoundError):
            build_project_context(missing)

    def test_file_path_raises_error(self):
        file_path = self.project / "main.py"

        with self.assertRaises(NotADirectoryError):
            build_project_context(file_path)


if __name__ == "__main__":
    unittest.main()
