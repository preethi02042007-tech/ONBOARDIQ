
from collections import Counter
from pathlib import Path


IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
    ".vscode",
    "dist",
    "build",
    "chroma_db",
}

IMPORTANT_FILES = {
    "README.md",
    "README.txt",
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "Dockerfile",
    "docker-compose.yml",
    "Makefile",
}

LANGUAGE_EXTENSIONS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript React",
    ".ts": "TypeScript",
    ".tsx": "TypeScript React",
    ".java": "Java",
    ".c": "C",
    ".h": "C/C++ Header",
    ".cpp": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
}


def analyze_project(project_path, max_files=2000):
    """
    Analyze an extracted software project.

    Returns a dictionary containing project structure,
    file counts, languages, and important files.
    """

    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Project directory does not exist.")

    if not root.is_dir():
        raise NotADirectoryError("Project path must be a directory.")

    if max_files <= 0:
        raise ValueError("max_files must be greater than zero.")

    files = []
    directories = []
    language_counts = Counter()
    extension_counts = Counter()
    important_files = []
    tree_lines = [root.name + "/"]

    def scan_directory(directory, prefix=""):
        try:
            entries = sorted(
                directory.iterdir(),
                key=lambda item: (item.is_file(), item.name.lower())
            )
        except PermissionError:
            return

        visible_entries = [
            entry for entry in entries
            if not (
                entry.is_dir()
                and entry.name in IGNORED_DIRECTORIES
            )
        ]

        for index, entry in enumerate(visible_entries):
            is_last = index == len(visible_entries) - 1
            connector = "└── " if is_last else "├── "

            relative_path = entry.relative_to(root).as_posix()

            if entry.is_dir():
                directories.append(relative_path)
                tree_lines.append(prefix + connector + entry.name + "/")

                extension_prefix = "    " if is_last else "│   "
                scan_directory(entry, prefix + extension_prefix)

            elif entry.is_file():
                if len(files) >= max_files:
                    continue

                files.append(relative_path)

                extension = entry.suffix.lower()

                if extension:
                    extension_counts[extension] += 1

                language = LANGUAGE_EXTENSIONS.get(extension)

                if language:
                    language_counts[language] += 1

                if entry.name in IMPORTANT_FILES:
                    important_files.append(relative_path)

                tree_lines.append(prefix + connector + entry.name)

    scan_directory(root)

    return {
        "project_name": root.name,
        "root_path": str(root),
        "total_files": len(files),
        "total_directories": len(directories),
        "languages": dict(language_counts.most_common()),
        "extensions": dict(extension_counts.most_common()),
        "important_files": sorted(important_files),
        "files": files,
        "directories": directories,
        "tree": "\n".join(tree_lines),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze a software project directory."
    )
    parser.add_argument("project_path", help="Path to the project directory")
    args = parser.parse_args()

    result = analyze_project(args.project_path)

    print("\nPROJECT ANALYSIS")
    print("=" * 50)
    print("Project:", result["project_name"])
    print("Files:", result["total_files"])
    print("Directories:", result["total_directories"])
    print("Languages:", result["languages"])
    print("\nIMPORTANT FILES:")
    for filename in result["important_files"]:
        print("-", filename)

    print("\nPROJECT STRUCTURE:")
    print(result["tree"])
