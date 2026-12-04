
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from codebase.zip_handler import extract_project_zip
from codebase.project_analyzer import analyze_project
from codebase.readme_analyzer import analyze_readme
from codebase.code_reader import read_project_source_files
from codebase.context_builder import build_project_context
from codebase.codebase_qa import ask_codebase_question


class TestCodebaseEndToEnd(unittest.TestCase):

    def test_complete_codebase_workflow(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            temp_path = Path(temp_dir)
            zip_path = temp_path / "sample_project.zip"

            # Create ZIP files directly at the project root.
            with zipfile.ZipFile(zip_path, "w") as archive:

                archive.writestr(
                    "README.md",
                    "# Sample Project\n"
                    "A simple Python greeting application.\n\n"
                    "## Installation\n"
                    "Run python main.py\n"
                )

                archive.writestr(
                    "main.py",
                    "def greet():\n"
                    "    return 'Hello, World!'\n\n"
                    "print(greet())\n"
                )

                archive.writestr(
                    "utils.py",
                    "def add(a, b):\n"
                    "    return a + b\n"
                )

            # Step 1: Extract ZIP.
            with patch(
                "codebase.zip_handler.UPLOAD_DIR",
                temp_path / "uploads",
            ):

                extracted_path = extract_project_zip(
                    zip_path,
                    "sample_project",
                )

            self.assertTrue(extracted_path.exists())

            # Step 2: Analyze project.
            project_info = analyze_project(extracted_path)
            self.assertIsInstance(project_info, dict)

            # Step 3: Analyze README.
            readme_info = analyze_readme(extracted_path)
            self.assertTrue(readme_info)

            # Step 4: Read source files.
            source_files = read_project_source_files(
                extracted_path
            )
            self.assertGreaterEqual(len(source_files), 2)

            # Step 5: Build project context.
            context_info = build_project_context(
                extracted_path
            )

            self.assertIn("context", context_info)
            self.assertGreater(
                context_info["context_characters"],
                0,
            )

            # Step 6: Ask a question using mocked Gemini.
            with patch(
                "codebase.codebase_qa.generate_response"
            ) as mock_gemini:

                mock_gemini.return_value = (
                    "This project is a Python greeting application."
                )

                answer = ask_codebase_question(
                    extracted_path,
                    "What does this project do?",
                )

            self.assertEqual(
                answer["answer"],
                "This project is a Python greeting application.",
            )

            self.assertEqual(
                answer["project_name"],
                "sample_project",
            )


if __name__ == "__main__":
    unittest.main()
