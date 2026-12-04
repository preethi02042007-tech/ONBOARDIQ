
from pathlib import Path

from codebase.project_analyzer import analyze_project
from codebase.code_reader import read_project_source_files
from codebase.readme_analyzer import analyze_readme


DEFAULT_MAX_CONTEXT_CHARS = 60_000


def build_project_context(
    project_path,
    max_context_chars=DEFAULT_MAX_CONTEXT_CHARS,
):
    """
    Build structured LLM context from a software project.

    Combines project structure, optional README documentation,
    and supported source code files.
    """

    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError(
            "Project directory does not exist."
        )

    if not root.is_dir():
        raise NotADirectoryError(
            "Project path must be a directory."
        )

    if max_context_chars <= 0:
        raise ValueError(
            "max_context_chars must be greater than zero."
        )

    # Step 1: Analyze project structure.
    project_info = analyze_project(root)

    # Step 2: Read source files.
    source_files = read_project_source_files(root)

    # Step 3: README is optional.
    try:
        readme_info = analyze_readme(root)

    except FileNotFoundError:
        readme_info = None

    sections = []

    sections.append(
        f"PROJECT NAME:\n{project_info['project_name']}"
    )

    sections.append(
        f"PROJECT LANGUAGES:\n{project_info['languages']}"
    )

    sections.append(
        f"PROJECT STRUCTURE:\n{project_info['tree']}"
    )

    # Add documentation only if README exists.
    if readme_info:

        sections.append(
            "README DESCRIPTION:\n"
            f"{readme_info['project_description']}"
        )

        sections.append(
            "README HEADINGS:\n"
            + "\n".join(readme_info["headings"])
        )

        sections.append(
            "INSTALLATION INSTRUCTIONS:\n"
            f"{readme_info['installation_instructions']}"
        )

        sections.append(
            "USAGE INSTRUCTIONS:\n"
            f"{readme_info['usage_instructions']}"
        )

        readme_description = readme_info["project_description"]

    else:

        sections.append(
            "README DOCUMENTATION:\n"
            "No README file was found in this project. "
            "Use the available source code and project structure "
            "to understand the project."
        )

        readme_description = ""

    # Add source code.
    sections.append("SOURCE CODE FILES:")

    for file_info in source_files:
        sections.append(
            f"\nFILE: {file_info['relative_path']}\n"
            f"{file_info['content']}"
        )

    full_context = "\n\n".join(sections)

    # Apply context size limit.
    truncated = len(full_context) > max_context_chars

    if truncated:
        full_context = full_context[:max_context_chars]

    return {
        "project_name": project_info["project_name"],
        "context": full_context,
        "context_characters": len(full_context),
        "truncated": truncated,
        "total_source_files": len(source_files),
        "total_project_files": project_info["total_files"],
        "languages": project_info["languages"],
        "readme_description": readme_description,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Build LLM context from a software project."
    )

    parser.add_argument(
        "project_path",
        help="Path to the project directory",
    )

    args = parser.parse_args()

    result = build_project_context(args.project_path)

    print("\nPROJECT CONTEXT")
    print("=" * 50)
    print("Project:", result["project_name"])
    print("Source files:", result["total_source_files"])
    print("Total project files:", result["total_project_files"])
    print("Languages:", result["languages"])
    print("Context characters:", result["context_characters"])
    print("Truncated:", result["truncated"])

    print("\nCONTEXT PREVIEW:")
    print(result["context"][:2000])
