
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from codebase.zip_handler import extract_project_zip


class TestZipHandler(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_dir.name)

        self.zip_path = self.test_root / "project.zip"

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_zip(self, files):
        with zipfile.ZipFile(self.zip_path, "w") as archive:
            for filename, content in files.items():
                archive.writestr(filename, content)

    @patch("codebase.zip_handler.UPLOAD_DIR")
    def test_extracts_valid_zip(self, mock_upload_dir):
        mock_upload_dir.__class__ = Path
        upload_dir = self.test_root / "uploads"
        upload_dir.mkdir()

        with patch("codebase.zip_handler.UPLOAD_DIR", upload_dir):
            self.create_zip({
                "README.md": "# Sample project",
                "main.py": "print('Hello')",
            })

            result = extract_project_zip(
                self.zip_path,
                "sample_project",
            )

            self.assertTrue(result.exists())
            self.assertEqual(
                (result / "README.md").read_text(),
                "# Sample project",
            )
            self.assertTrue((result / "main.py").exists())

    def test_missing_zip_raises_error(self):
        missing_path = self.test_root / "missing.zip"

        with self.assertRaises(FileNotFoundError):
            extract_project_zip(missing_path)

    def test_invalid_zip_raises_error(self):
        self.zip_path.write_text("This is not a ZIP file")

        with self.assertRaises(ValueError):
            extract_project_zip(self.zip_path)

    @patch("codebase.zip_handler.UPLOAD_DIR")
    def test_rejects_path_traversal(self, mock_upload_dir):
        upload_dir = self.test_root / "uploads"
        upload_dir.mkdir()

        with patch("codebase.zip_handler.UPLOAD_DIR", upload_dir):
            self.create_zip({
                "../outside.txt": "malicious content",
            })

            with self.assertRaises(ValueError):
                extract_project_zip(
                    self.zip_path,
                    "malicious_project",
                )

    @patch("codebase.zip_handler.UPLOAD_DIR")
    def test_rejects_existing_project(self, mock_upload_dir):
        upload_dir = self.test_root / "uploads"
        upload_dir.mkdir()

        with patch("codebase.zip_handler.UPLOAD_DIR", upload_dir):
            existing = upload_dir / "sample_project"
            existing.mkdir()

            self.create_zip({
                "main.py": "print('Hello')",
            })

            with self.assertRaises(FileExistsError):
                extract_project_zip(
                    self.zip_path,
                    "sample_project",
                )


if __name__ == "__main__":
    unittest.main()
