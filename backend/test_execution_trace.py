
import pytest

from app.services.call_graph import trace_execution_flow


@pytest.fixture
def call_graph():
    return {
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


def test_direct_recursion():
    graph = {
        "nodes": [{"id": "A", "name": "A"}],
        "edges": [
            {"source": "A", "target": "A", "line": 10}
        ]
    }

    result = trace_execution_flow(graph, "A")

    child = result["execution_tree"]["children"][0]

    assert child["function_id"] == "A"
    assert child["cycle"] is True
    assert result["total_nodes"] == 1
    assert result["truncated"] is False


def test_mutual_recursion_and_branching(call_graph):
    result = trace_execution_flow(call_graph, "A")

    root = result["execution_tree"]
    node_b = root["children"][0]

    assert node_b["function_id"] == "B"
    assert node_b["children"][0]["cycle"] is True
    assert node_b["children"][0]["function_id"] == "A"
    assert node_b["children"][1]["function_id"] == "C"
    assert result["total_nodes"] == 3
    assert result["truncated"] is False


def test_maximum_depth_limit(call_graph):
    result = trace_execution_flow(
        call_graph,
        "A",
        max_depth=1,
        max_nodes=100
    )

    node_b = result["execution_tree"]["children"][0]

    assert result["total_nodes"] == 2
    assert result["truncated"] is True
    assert node_b["truncated"] is True
    assert node_b["children"] == []


def test_maximum_node_limit(call_graph):
    result = trace_execution_flow(
        call_graph,
        "A",
        max_depth=5,
        max_nodes=2
    )

    node_b = result["execution_tree"]["children"][0]

    assert result["total_nodes"] == 2
    assert result["truncated"] is True
    assert node_b["truncated"] is True
    assert node_b["children"] == []
