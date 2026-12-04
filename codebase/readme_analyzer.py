
from pathlib import Path
import re


README_NAMES = (
    "README.md",
    "README.rst",
    "README.txt",
    "README",
)

MAX_README_SIZE = 1_000_000


def find_readme(project_path):
    """Find the project's README file."""

    root = Path(project_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Project directory does not exist.")

    if not root.is_dir():
        raise NotADirectoryError("Project path must be a directory.")

    for name in README_NAMES:
        candidate = root / name

        if candidate.is_file() and not candidate.is_symlink():
            return candidate

    raise FileNotFoundError("No README file found in the project.")


def analyze_readme(project_path):
    """
    Extract useful information from a project's README.

    Returns the README content, description, headings,
    installation instructions, and usage instructions.
    """

    readme_path = find_readme(project_path)

    if readme_path.stat().st_size > MAX_README_SIZE:
        raise ValueError("README file is too large to analyze.")

    content = readme_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    lines = content.splitlines()

    headings = []
    for line in lines:
        match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)

        if match:
            headings.append(match.group(1).strip())

    description = ""

    for line in lines:
        stripped = line.strip()

        if (
            stripped
            and not stripped.startswith("#")
            and not stripped.startswith("![")
            and not stripped.startswith("[")
            and not stripped.startswith("```")
            and not stripped.startswith("<")
            and not stripped.startswith("---")
        ):
            description = stripped
            break

    installation = []
    usage = []

    current_section = None
    code_block = False

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("```"):
            code_block = not code_block

        if not code_block:
            heading = re.match(
                r"^\s{0,3}#{1,6}\s+(.+)",
                line,
            )

            if heading:
                section_name = heading.group(1).lower()

                if any(word in section_name for word in (
                    "install", "setup", "getting started"
                )):
                    current_section = "installation"

                elif any(word in section_name for word in (
                    "usage", "run", "example", "quick start"
                )):
                    current_section = "usage"

                else:
                    current_section = None

                continue

        if current_section == "installation":
            installation.append(line)

        elif current_section == "usage":
            usage.append(line)

    return {
        "readme_path": str(readme_path),
        "project_description": description,
        "headings": headings,
        "installation_instructions": "\n".join(installation).strip(),
        "usage_instructions": "\n".join(usage).strip(),
        "total_lines": len(lines),
        "content": content,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze a project's README file."
    )

    parser.add_argument(
        "project_path",
        help="Path to the project directory",
    )

    args = parser.parse_args()
    result = analyze_readme(args.project_path)

    print("\nREADME ANALYSIS")
    print("=" * 50)
    print("Description:", result["project_description"])
    print("Total lines:", result["total_lines"])

    print("\nHEADINGS:")
    for heading in result["headings"]:
        print("-", heading)

    print("\nINSTALLATION:")
    print(result["installation_instructions"] or "Not provided")

    print("\nUSAGE:")
    print(result["usage_instructions"] or "Not provided")
