from app.services.code_parser import parse_python_file
from app.services.code_chunker import chunk_code
from app.services.vector_store import (
    initialize_collection,
    store_code_chunks
)

file_path = (
    "storage/repositories/1/backend/"
    "app/services/repository_service.py"
)

parsed_file = parse_python_file(file_path)
chunks = chunk_code(parsed_file)

initialize_collection()

stored_count = store_code_chunks(
    chunks,
    repository_id=1
)

print("Total chunks:", len(chunks))
print("Successfully stored:", stored_count)