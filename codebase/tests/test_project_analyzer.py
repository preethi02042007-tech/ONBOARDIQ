
import tempfile
import unittest
from pathlib import Path

from codebase.project_analyzer import analyze_project


class TestProjectAnalyzer(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project = Path(self.temp_dir.name) / "sample_project"
        self.project.mkdir()

        (self.project / "README.md").write_text(
            "# Sample Project",
            encoding="utf-8",
        )

        (self.project / "requirements.txt").write_text(
            "requests",
            encoding="utf-8",
        )

        (self.project / "main.py").write_text(
            "print('Hello')",
            encoding="utf-8",
        )

        src = self.project / "src"
        src.mkdir()

        (src / "app.js").write_text(
            "console.log('Hello')",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_analyzes_project_name(self):
        result = analyze_project(self.project)

        self.assertEqual(
            result["project_name"],
            "sample_project",
        )

    def test_counts_files_and_directories(self):
        result = analyze_project(self.project)

        self.assertEqual(result["total_files"], 4)
        self.assertEqual(result["total_directories"], 1)

    def test_detects_programming_languages(self):
        result = analyze_project(self.project)

        self.assertEqual(result["languages"]["Python"], 1)
        self.assertEqual(result["languages"]["JavaScript"], 1)

    def test_identifies_important_files(self):
        result = analyze_project(self.project)

        self.assertIn(
            "README.md",
            result["important_files"],
        )
        self.assertIn(
            "requirements.txt",
            result["important_files"],
        )

    def test_generates_project_tree(self):
        result = analyze_project(self.project)

        self.assertIn("main.py", result["tree"])
        self.assertIn("src/", result["tree"])
        self.assertIn("app.js", result["tree"])

    def test_ignores_unnecessary_directories(self):
        ignored = self.project / "__pycache__"
        ignored.mkdir()

        (ignored / "temporary.pyc").write_text(
            "temporary",
            encoding="utf-8",
        )

        result = analyze_project(self.project)

        self.assertNotIn("__pycache__", result["directories"])
        self.assertNotIn(
            "__pycache__/temporary.pyc",
            result["files"],
        )

    def test_missing_directory_raises_error(self):
        missing = self.project / "missing"

        with self.assertRaises(FileNotFoundError):
            analyze_project(missing)

    def test_file_path_raises_error(self):
        file_path = self.project / "main.py"

        with self.assertRaises(NotADirectoryError):
            analyze_project(file_path)

    def test_invalid_max_files_raises_error(self):
        with self.assertRaises(ValueError):
            analyze_project(self.project, max_files=0)


if __name__ == "__main__":
    unittest.main()

