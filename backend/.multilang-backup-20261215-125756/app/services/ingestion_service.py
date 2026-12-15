
from pathlib import Path

from app.services.file_scanner import scan_repository
from app.services.code_parser import parse_python_file
from app.services.code_chunker import chunk_code
from app.services.vector_store import (
    replace_repository_chunks
)


def ingest_codebase(repository_path: str, repository_id: int):
    root = Path(repository_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository directory does not exist")

    scanned_files = scan_repository(str(root))

    all_chunks = []
    parsed_files = 0
    failed_files = []
    skipped_files = 0

    for file_info in scanned_files:
        relative_path = file_info["file_path"]

        if file_info["extension"] != ".py":
            skipped_files += 1
            continue

        absolute_path = root / relative_path

        try:
            parsed_file = parse_python_file(str(absolute_path))
            parsed_file["file_path"] = relative_path

            chunks = chunk_code(parsed_file)

            # Preserve module-level code if no symbols were extracted.
            if not chunks:
                source = absolute_path.read_text(encoding="utf-8")

                if source.strip():
                    lines = source.splitlines()

                    chunks.append({
                        "chunk_id": f"{relative_path}::module::0",
                        "content": source[:4000],
                        "metadata": {
                            "file_path": relative_path,
                            "symbol_name": Path(relative_path).stem,
                            "qualified_name": Path(relative_path).stem,
                            "symbol_type": "module",
                            "start_line": 1,
                            "end_line": min(len(lines), 4000),
                            "docstring": None,
                            "arguments": [],
                            "imports": parsed_file["imports"],
                            "chunk_index": 0
                        }
                    })

            all_chunks.extend(chunks)
            parsed_files += 1

        except Exception as error:
            failed_files.append({
                "file_path": relative_path,
                "error": str(error)
            })

    # A completely unsuccessful parse should not replace a valid index.
    # Never replace an existing index with incomplete or empty results.
    if failed_files:
        raise RuntimeError(
            f"Failed to parse {len(failed_files)} Python file(s). "
            f"Details: {failed_files[:5]}"
        )

    if not all_chunks:
        raise ValueError(
            "No indexable Python code chunks were found. "
            "The existing index was preserved."
        )

    stored_chunks = replace_repository_chunks(
        all_chunks,
        repository_id
    )

    return {
        "status": "completed",
        "repository_id": repository_id,
        "scanned_files": len(scanned_files),
        "parsed_files": parsed_files,
        "skipped_files": skipped_files,
        "failed_files": failed_files,
        "total_chunks": len(all_chunks),
        "stored_chunks": stored_chunks
    }
