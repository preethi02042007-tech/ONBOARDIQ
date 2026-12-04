
import tempfile
import unittest
from pathlib import Path

from codebase.readme_analyzer import (
    analyze_readme,
    find_readme,
)


class TestReadmeAnalyzer(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project = Path(self.temp_dir.name) / "sample_project"
        self.project.mkdir()

        self.readme = self.project / "README.md"

        self.readme.write_text(
            "# Sample Project\n"
            "\n"
            "A project that demonstrates code analysis.\n"
            "\n"
            "## Installation\n"
            "\n"
            "1. Install Python.\n"
            "2. Run pip install -r requirements.txt.\n"
            "\n"
            "## Usage\n"
            "\n"
            "Run python main.py to start the project.\n"
            "\n"
            "## Features\n"
            "\n"
            "- Code analysis\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_finds_readme(self):
        result = find_readme(self.project)
        self.assertEqual(result.name, "README.md")

    def test_extracts_project_description(self):
        result = analyze_readme(self.project)

        self.assertEqual(
            result["project_description"],
            "A project that demonstrates code analysis.",
        )

    def test_extracts_headings(self):
        result = analyze_readme(self.project)

        self.assertIn("Installation", result["headings"])
        self.assertIn("Usage", result["headings"])
        self.assertIn("Features", result["headings"])

    def test_extracts_installation_instructions(self):
        result = analyze_readme(self.project)

        self.assertIn(
            "Install Python",
            result["installation_instructions"],
        )

    def test_extracts_usage_instructions(self):
        result = analyze_readme(self.project)

        self.assertIn(
            "python main.py",
            result["usage_instructions"],
        )

    def test_counts_lines(self):
        result = analyze_readme(self.project)

        self.assertGreater(result["total_lines"], 0)

    def test_returns_full_content(self):
        result = analyze_readme(self.project)

        self.assertIn(
            "Sample Project",
            result["content"],
        )

    def test_missing_readme_raises_error(self):
        self.readme.unlink()

        with self.assertRaises(FileNotFoundError):
            analyze_readme(self.project)

    def test_missing_directory_raises_error(self):
        missing = self.project / "missing"

        with self.assertRaises(FileNotFoundError):
            analyze_readme(missing)

    def test_file_path_raises_error(self):
        with self.assertRaises(NotADirectoryError):
            analyze_readme(self.readme)

    def test_rejects_oversized_readme(self):
        self.readme.write_text(
            "A" * 1_000_001,
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            analyze_readme(self.project)


if __name__ == "__main__":
    unittest.main()
