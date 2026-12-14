from pprint import pprint
from app.services.dependency_analyzer import analyze_dependencies

from pprint import pprint
from app.services.dependency_analyzer import (
    analyze_dependencies,
    analyze_function_calls
)

file_path = (
    "storage/repositories/1/backend/"
    "app/services/repository_service.py"
)

print("\nFUNCTION CALLS:")
calls = analyze_function_calls(file_path)

print("TOTAL FUNCTION CALLS:", len(calls))
pprint(calls)


file_path = (
    "storage/repositories/1/backend/"
    "app/services/repository_service.py"
)

dependencies = analyze_dependencies(file_path)

print("TOTAL DEPENDENCIES:", len(dependencies))
pprint(dependencies)