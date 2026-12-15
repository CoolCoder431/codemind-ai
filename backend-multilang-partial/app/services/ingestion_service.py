from collections import Counter
from pathlib import Path

from app.services.file_scanner import scan_repository
from app.services.language_registry import detect_language, SUPPORTED_LANGUAGES
from app.services.code_parser import parse_code_file
from app.services.code_chunker import chunk_code
from app.services.vector_store import replace_repository_chunks


def _module_chunk(relative_path: str, parsed_file: dict, source: str) -> dict:
    lines = source.splitlines()
    stem = Path(relative_path).stem
    return {
        "chunk_id": f"{relative_path}::module::0",
        "content": source[:4000],
        "metadata": {
            "file_path": relative_path,
            "language": parsed_file.get("language", "unknown"),
            "symbol_name": stem,
            "qualified_name": stem,
            "symbol_type": "module",
            "start_line": 1,
            "end_line": min(len(lines), max(1, len(source[:4000].splitlines()))),
            "docstring": None,
            "arguments": [],
            "imports": parsed_file.get("imports", []),
            "chunk_index": 0,
        },
    }


def ingest_codebase(repository_path: str, repository_id: int):
    root = Path(repository_path).resolve()
    if not root.is_dir():
        raise ValueError("Repository directory does not exist")

    scanned_files = scan_repository(str(root))
    all_chunks = []
    parsed_files = 0
    failed_files = []
    skipped_files = 0
    language_counts = Counter()

    for file_info in scanned_files:
        relative_path = file_info["file_path"]
        language = detect_language(relative_path)

        # The scanner also discovers documentation/configuration and some
        # other source types. This milestone parses the six declared languages.
        if language is None or language not in SUPPORTED_LANGUAGES:
            skipped_files += 1
            continue

        absolute_path = root / relative_path

        try:
            parsed_file = parse_code_file(str(absolute_path))
            parsed_file["file_path"] = relative_path
            chunks = chunk_code(parsed_file)

            # Preserve meaningful module-level code (including React components
            # and Java files with no extractable declarations).
            if not chunks:
                source = absolute_path.read_text(encoding="utf-8")
                if source.strip():
                    chunks.append(_module_chunk(relative_path, parsed_file, source))

            all_chunks.extend(chunks)
            parsed_files += 1
            language_counts[language] += 1

        except Exception as error:
            failed_files.append({
                "file_path": relative_path,
                "language": language,
                "error": str(error),
            })

    # Do not replace a good index when parsing was incomplete.
    if failed_files:
        raise RuntimeError(
            f"Failed to parse {len(failed_files)} supported source file(s). "
            f"Details: {failed_files[:5]}"
        )

    if not all_chunks:
        raise ValueError(
            "No indexable code chunks were found. Supported languages: "
            "Python, JavaScript, JSX, TypeScript, TSX and Java. "
            "The existing index was preserved."
        )

    stored_chunks = replace_repository_chunks(all_chunks, repository_id)

    return {
        "status": "completed",
        "repository_id": repository_id,
        "scanned_files": len(scanned_files),
        "parsed_files": parsed_files,
        "skipped_files": skipped_files,
        "failed_files": failed_files,
        "languages": dict(sorted(language_counts.items())),
        "supported_languages": list(SUPPORTED_LANGUAGES),
        "total_chunks": len(all_chunks),
        "stored_chunks": stored_chunks,
    }
