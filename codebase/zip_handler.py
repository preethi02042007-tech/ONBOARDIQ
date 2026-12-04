
import zipfile
from pathlib import Path, PurePosixPath
from typing import Union


PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = PROJECT_ROOT / "uploaded_projects"

MAX_FILES = 2000
MAX_UNCOMPRESSED_SIZE = 100 * 1024 * 1024  # 100 MB


def extract_project_zip(
    zip_file: Union[str, Path],
    project_name: str = "uploaded_project",
) -> Path:
    """
    Safely extract a project ZIP file.

    Returns:
        Path to the extracted project directory.
    """

    zip_path = Path(zip_file).resolve()

    if not zip_path.is_file():
        raise FileNotFoundError(f"ZIP file not found: {zip_path}")

    if not zipfile.is_zipfile(zip_path):
        raise ValueError("The uploaded file is not a valid ZIP archive.")

    if not project_name or project_name in {".", ".."}:
        raise ValueError("Invalid project name.")

    if Path(project_name).name != project_name:
        raise ValueError("Project name must not contain directory paths.")

    destination = (UPLOAD_DIR / project_name).resolve()

    if not destination.is_relative_to(UPLOAD_DIR.resolve()):
        raise ValueError("Invalid extraction destination.")

    with zipfile.ZipFile(zip_path, "r") as archive:

        members = archive.infolist()

        if len(members) > MAX_FILES:
            raise ValueError("ZIP contains too many files.")

        total_size = sum(member.file_size for member in members)

        if total_size > MAX_UNCOMPRESSED_SIZE:
            raise ValueError("ZIP exceeds the maximum extraction size.")

        for member in members:
            member_path = member.filename.replace("\\", "/")
            relative_path = PurePosixPath(member_path)

            if (
                relative_path.is_absolute()
                or ".." in relative_path.parts
                or not relative_path.parts
                or (relative_path.parts and ":" in relative_path.parts[0])
            ):
                raise ValueError(
                    f"Unsafe path detected in ZIP: {member.filename}"
                )

            unix_mode = member.external_attr >> 16
            file_type = unix_mode & 0o170000

            # Reject symbolic links and other special file types.
            if file_type not in (0, 0o040000, 0o100000):
                raise ValueError(
                    f"Unsupported file type in ZIP: {member.filename}"
                )

            target = (destination / Path(*relative_path.parts)).resolve()

            if not target.is_relative_to(destination):
                raise ValueError(
                    f"Unsafe extraction path: {member.filename}"
                )

        if destination.exists():
            raise FileExistsError(
                f"Project already exists: {destination}"
            )

        destination.mkdir(parents=True, exist_ok=False)

        try:
            archive.extractall(destination)
        except Exception:
            import shutil
            shutil.rmtree(destination, ignore_errors=True)
            raise

    return destination
