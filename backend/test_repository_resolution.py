
from app.services.repository_analyzer import (
    analyze_repository,
    resolve_repository_calls
)

repository_path = "storage/repositories/1"

analysis = analyze_repository(repository_path)

resolved_calls = resolve_repository_calls(analysis)

internal_calls = [
    call for call in resolved_calls
    if call["resolution"] == "internal"
]

print("TOTAL DEFINITIONS:", len(analysis["definitions"]))
print("TOTAL IMPORTS:", len(analysis["imports"]))
print("TOTAL CALLS:", len(analysis["calls"]))
print("INTERNAL CALLS:", len(internal_calls))

print("\nRESOLVED INTERNAL CALLS:")

for call in internal_calls:
    print(
        f'{call["module"]}.{call["caller"]}'
        f' -> {call["target_module"]}.{call["target_function"]}'
        f' (line {call["line"]})'
    )
