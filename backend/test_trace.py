from app.services.call_graph import trace_execution_flow

graph = {
    "nodes": [
        {"id": "A", "name": "A"},
        {"id": "B", "name": "B"},
        {"id": "C", "name": "C"}
    ],
    "edges": [
        {"source": "A", "target": "B", "line": 10},
        {"source": "B", "target": "A", "line": 20},
        {"source": "B", "target": "C", "line": 30}
    ]
}

result = trace_execution_flow(
    graph,
    "A",
    max_depth=5,
    max_nodes=100
)

print(result)

depth_result = trace_execution_flow(
    graph,
    "A",
    max_depth=1,
    max_nodes=100
)

print("\nDEPTH TEST:")
print(depth_result)

node_result = trace_execution_flow(
    graph,
    "A",
    max_depth=5,
    max_nodes=2
)

print("\nNODE LIMIT TEST:")
print(node_result)