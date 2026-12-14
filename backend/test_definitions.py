from pprint import pprint
from app.services.dependency_analyzer import analyze_function_definitions

file_path = (
    "storage/repositories/1/backend/"
    "app/services/repository_service.py"
)

definitions = analyze_function_definitions(file_path)

print("TOTAL DEFINITIONS:", len(definitions))
pprint(definitions)