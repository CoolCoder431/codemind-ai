"""Language detection for the first multi-language ingestion milestone."""

from pathlib import Path

EXTENSION_TO_LANGUAGE = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".mts": "typescript",
    ".cts": "typescript",
    ".java": "java",
}

SUPPORTED_LANGUAGES = tuple(sorted(set(EXTENSION_TO_LANGUAGE.values())))


def detect_language(file_path: str) -> str | None:
    return EXTENSION_TO_LANGUAGE.get(Path(file_path).suffix.lower())
