
from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".c", ".h", ".cpp", ".cs",
    ".go", ".rs", ".php", ".rb", ".swift",
    ".kt", ".html", ".css", ".sql",
}

IGNORED_DIRECTORIES = {
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", ".idea", ".vscode",
    "dist", "build", "chroma_db",
}

IGNORED_FILENAMES = {
    ".env", ".env.local", ".env.production",
    "id_rsa", "id_ed25519",
}

MAX_FILE_SIZE = 200 * 1024  # 200 KB


def read_source_file(file_path, max_size=MAX_FILE_SIZE):
    """
    Read one supported source-code file safely.

    Returns file information and its text content.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if path.is_symlink():
        raise ValueError("Symbolic links are not supported.")

    if not path.is_file():
        raise ValueError("Path must point to a file.")

    if path.name.lower() in IGNORED_FILENAMES:
        raise ValueError("Sensitive files cannot be read.")

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported source file type: {path.suffix}"
        )

    if max_size <= 0:
        raise ValueError("max_size must be greater than zero.")

    file_size = path.stat().st_size

    if file_size > max_size:
        raise ValueError("File exceeds the maximum allowed size.")

    content = path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    return {
        "file_name": path.name,
        "file_path": str(path),
        "extension": path.suffix.lower(),
        "content": content,
        "total_lines": len(content.splitlines()),
        "size_bytes": file_size,
    }


def read_project_source_files(
    project_path,
    max_files=100,
    max_file_size=MAX_FILE_SIZE,
):
    """
    Read supported source files from a project directory.

    Skips ignored directories, symbolic links, sensitive files,
    unsupported extensions, and oversized files.
    """

    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Project directory does not exist.")

    if not root.is_dir():
        raise NotADirectoryError(
            "Project path must be a directory."
        )

    if max_files <= 0:
        raise ValueError("max_files must be greater than zero.")

    if max_file_size <= 0:
        raise ValueError("max_file_size must be greater than zero.")

    source_files = []

    for current_dir, directories, filenames in __import__(
        "os"
    ).walk(root, followlinks=False):

        current_path = Path(current_dir)

        directories[:] = [
            name for name in directories
            if name not in IGNORED_DIRECTORIES
            and not (current_path / name).is_symlink()
        ]

        for filename in sorted(filenames):
            if len(source_files) >= max_files:
                return source_files

            file_path = current_path / filename

            if file_path.is_symlink():
                continue

            if filename.lower() in IGNORED_FILENAMES:
                continue

            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            try:
                result = read_source_file(
                    file_path,
                    max_size=max_file_size,
                )

                result["relative_path"] = (
                    file_path.relative_to(root).as_posix()
                )

                source_files.append(result)

            except (OSError, ValueError):
                continue

    return source_files
