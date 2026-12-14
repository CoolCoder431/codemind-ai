
from pprint import pprint

from app.services.dependency_analyzer import (
    analyze_function_calls,
    analyze_function_definitions
)

from app.services.call_graph import resolve_internal_calls

file_path = (
    "storage/repositories/1/backend/"
    "app/services/repository_service.py"
)

calls = analyze_function_calls(file_path)
definitions = analyze_function_definitions(file_path)

resolved = resolve_internal_calls(calls, definitions)

print("RESOLVED CALLS:")
pprint(resolved)
