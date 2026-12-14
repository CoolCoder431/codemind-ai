
from app.services.code_parser import parse_python_file
from app.services.code_chunker import chunk_code


file_path = (
    "storage/repositories/1/backend/app/services/repository_service.py"
)

parsed_file = parse_python_file(file_path)

chunks = chunk_code(parsed_file, max_chars=1000)

for chunk in chunks:
    print("\n" + "=" * 60)
    print("CHUNK ID:", chunk["chunk_id"])
    print("METADATA:", chunk["metadata"])
    print("CONTENT:\n", chunk["content"])

print("\nTOTAL CHUNKS:", len(chunks))
