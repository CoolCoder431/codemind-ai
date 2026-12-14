
from app.services.repository_analyzer import analyze_repository
from app.services.dependency_graph import build_dependency_graph
from app.services.dependency_graph import find_dependents , find_all_dependents

repository_path = "app"

analysis = analyze_repository(repository_path)

graph = build_dependency_graph(repository_path, analysis)

print("\n========== DEPENDENCY GRAPH ==========")

print("TOTAL FILES:", len(graph["nodes"]))
print("INTERNAL DEPENDENCIES:", len(graph["edges"]))
print("UNRESOLVED IMPORTS:", len(graph["unresolved_imports"]))

print("\n========== INTERNAL EDGES ==========")

for edge in graph["edges"]:
    print(f'{edge["source"]} -> {edge["target"]}')



print("\n========== REVERSE DEPENDENCIES ==========")

target_file = "core/database.py"

dependents = find_dependents(graph, target_file)

print(f"\nFiles depending on {target_file}:")

for item in dependents:
    print(f'{item["file"]} (line {item["line"]})')


print("\n========== TRANSITIVE DEPENDENCIES ==========")

all_dependents = find_all_dependents(graph, target_file)

for file in all_dependents:
    print(file)

print("\nTOTAL AFFECTED FILES:", len(all_dependents))
