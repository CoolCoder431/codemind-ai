
def split_source(source_code: str, start_line: int, max_chars: int):
    lines = source_code.splitlines(keepends=True)

    chunks = []
    current_lines = []
    current_size = 0
    current_start = start_line

    for line in lines:
        if len(line) > max_chars:
            if current_lines:
                chunks.append({
                    "content": "".join(current_lines),
                    "start_line": current_start,
                    "end_line": current_start + len(current_lines) - 1
                })

                current_start += len(current_lines)
                current_lines = []
                current_size = 0

            for offset in range(0, len(line), max_chars):
                part = line[offset:offset + max_chars]

                chunks.append({
                    "content": part,
                    "start_line": current_start,
                    "end_line": current_start
                })

            current_start += 1
            continue

        if current_size + len(line) > max_chars and current_lines:
            chunks.append({
                "content": "".join(current_lines),
                "start_line": current_start,
                "end_line": current_start + len(current_lines) - 1
            })

            current_start += len(current_lines)
            current_lines = []
            current_size = 0

        current_lines.append(line)
        current_size += len(line)

    if current_lines:
        chunks.append({
            "content": "".join(current_lines),
            "start_line": current_start,
            "end_line": current_start + len(current_lines) - 1
        })

    return chunks


def chunk_code(parsed_file: dict, max_chars: int = 4000):
    file_path = parsed_file["file_path"]
    imports = parsed_file["imports"]
    symbols = parsed_file["symbols"]
    language = parsed_file.get("language", "unknown")

    chunks = []

    for symbol in symbols:
        source_code = symbol["source_code"]

        if not source_code:
            continue

        parts = split_source(
            source_code=source_code,
            start_line=symbol["start_line"],
            max_chars=max_chars
        )

        for index, part in enumerate(parts):
            chunks.append({
                "chunk_id": (
                    f"{file_path}::{symbol['qualified_name']}::{index}"
                ),
                "content": part["content"],
                "metadata": {
                    "file_path": file_path,
                    "language": language,
                    "symbol_name": symbol["name"],
                    "qualified_name": symbol["qualified_name"],
                    "symbol_type": symbol["type"],
                    "start_line": part["start_line"],
                    "end_line": part["end_line"],
                    "docstring": symbol["docstring"],
                    "arguments": symbol["arguments"],
                    "imports": imports,
                    "chunk_index": index
                }
            })

    return chunks
