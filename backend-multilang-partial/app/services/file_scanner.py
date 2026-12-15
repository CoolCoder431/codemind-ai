
from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts",
    ".java", ".cpp", ".c", ".h", ".hpp",
    ".go", ".rs", ".php", ".rb", ".cs",
    ".swift", ".kt", ".sql", ".html", ".css",
    ".json", ".yaml", ".yml", ".md", ".sh"
}

IGNORED_DIRECTORIES = {
    ".git", ".venv", "venv", "node_modules",
    "__pycache__", "dist", "build",
    ".idea", ".vscode", ".next", "coverage"
}

IGNORED_FILES = {
    ".env", ".env.local", ".env.production",
    "id_rsa", "id_ed25519"
}

MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB


def scan_repository(repository_path: str):
    root = Path(repository_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository directory does not exist")

    scanned_files = []

    for file_path in root.rglob("*"):

        if not file_path.is_file():
            continue

        relative_path = file_path.relative_to(root)

        if any(part in IGNORED_DIRECTORIES for part in relative_path.parts):
            continue

        if file_path.name in IGNORED_FILES:
            continue

        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        try:
            file_size = file_path.stat().st_size

            if file_size > MAX_FILE_SIZE:
                continue

            with file_path.open("rb") as file:
                content = file.read()

            if b"\x00" in content:
                continue

            content.decode("utf-8")

            scanned_files.append({
                "file_path": str(relative_path),
                "extension": file_path.suffix.lower(),
                "size": file_size
            })

        except (OSError, UnicodeDecodeError):
            continue

    return scanned_files
