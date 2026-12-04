
import tempfile
import unittest
from pathlib import Path

from codebase.code_reader import (
    read_source_file,
    read_project_source_files,
)


class TestCodeReader(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project = Path(self.temp_dir.name) / "sample_project"
        self.project.mkdir()

        self.python_file = self.project / "main.py"
        self.python_file.write_text(
            "print('Hello World')\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_reads_python_file(self):
        result = read_source_file(self.python_file)

        self.assertEqual(result["file_name"], "main.py")
        self.assertIn("Hello World", result["content"])

    def test_counts_lines(self):
        result = read_source_file(self.python_file)

        self.assertEqual(result["total_lines"], 1)

    def test_reads_project_source_files(self):
        result = read_project_source_files(self.project)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["relative_path"], "main.py")

    def test_ignores_unsupported_files(self):
        text_file = self.project / "notes.txt"
        text_file.write_text("Do not read this")

        result = read_project_source_files(self.project)

        self.assertEqual(len(result), 1)

    def test_ignores_sensitive_files(self):
        env_file = self.project / ".env"
        env_file.write_text("SECRET_KEY=test")

        result = read_project_source_files(self.project)

        self.assertEqual(len(result), 1)

    def test_ignores_unnecessary_directories(self):
        ignored = self.project / "__pycache__"
        ignored.mkdir()

        (ignored / "temporary.py").write_text(
            "print('temporary')"
        )

        result = read_project_source_files(self.project)

        self.assertEqual(len(result), 1)

    def test_rejects_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_source_file(self.project / "missing.py")

    def test_rejects_unsupported_file(self):
        text_file = self.project / "notes.txt"
        text_file.write_text("Hello")

        with self.assertRaises(ValueError):
            read_source_file(text_file)

    def test_rejects_oversized_file(self):
        with self.assertRaises(ValueError):
            read_source_file(self.python_file, max_size=2)

    def test_rejects_invalid_max_files(self):
        with self.assertRaises(ValueError):
            read_project_source_files(
                self.project,
                max_files=0,
            )


if __name__ == "__main__":
    unittest.main()
