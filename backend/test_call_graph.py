
from pprint import pprint

from app.services.dependency_analyzer import analyze_function_calls
from app.services.call_graph import build_call_graph

file_path = (
    "storage/repositories/1/backend/"
    "app/services/repository_service.py"
)

calls = analyze_function_calls(file_path)
graph = build_call_graph(calls)

print("TOTAL NODES:", len(graph["nodes"]))
print("TOTAL EDGES:", len(graph["edges"]))

pprint(graph)
