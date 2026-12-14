
from app.services.repository_analyzer import (
    analyze_repository,
    resolve_repository_calls
)
from app.services.call_graph import (
    find_direct_callers,
    find_all_callers
)
from app.services.call_graph import build_call_graph


repository_path = "app"

analysis = analyze_repository(repository_path)

resolved_calls = resolve_repository_calls(analysis)

graph = build_call_graph(resolved_calls)

internal_calls = [
    call for call in resolved_calls
    if call["resolution"] == "internal"
]

unresolved_calls = [
    call for call in resolved_calls
    if call["resolution"] == "unresolved"
]

print("\n========== REPOSITORY CALL GRAPH ==========")

print("TOTAL FUNCTIONS:", len(analysis["definitions"]))
print("TOTAL CALLS:", len(resolved_calls))
print("RESOLVED INTERNAL CALLS:", len(internal_calls))
print("UNRESOLVED CALLS:", len(unresolved_calls))

print("\n========== INTERNAL CALL EDGES ==========")

for call in internal_calls:
    print(
        f'{call["file_path"]} :: {call["caller"]}'
        f' -> {call["target_file"]} :: '
        f'{call["target_function"]}'
        f' (line {call["line"]})'
    )

print("\n========== GRAPH SUMMARY ==========")

print("TOTAL NODES:", len(graph["nodes"]))
print("TOTAL EDGES:", len(graph["edges"]))
target = "services/repository_service.py::create_repository"

print("\n========== DIRECT CALLERS ==========")
print(find_direct_callers(graph, target))

print("\n========== ALL CALLERS ==========")
print(find_all_callers(graph, target))