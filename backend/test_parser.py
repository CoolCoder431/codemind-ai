from pprint import pprint

from app.services.code_parser import parse_python_file


file_path = "storage/repositories/1/backend/app/services/repository_service.py"

result = parse_python_file(file_path)

print("FILE:", result["file_path"])

print("\nIMPORTS:")
pprint(result["imports"])

print("\nCODE STRUCTURE:")
pprint(result["symbols"])

print("\nTOTAL SYMBOLS:", len(result["symbols"]))
