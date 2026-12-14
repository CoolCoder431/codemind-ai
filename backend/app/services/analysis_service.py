
from app.services.repository_analyzer import (
    analyze_repository,
    resolve_repository_calls
)
from app.services.dependency_graph import (
    build_dependency_graph,
    find_dependents,
    find_all_dependents
)
from app.services.call_graph import (
    build_call_graph,
    find_direct_callers,
    find_all_callers
)


def analyze_codebase(repository_path: str):
    # 1. Analyze repository source code.
    analysis = analyze_repository(repository_path)

    # 2. Resolve internal function calls.
    resolved_calls = resolve_repository_calls(analysis)

    # 3. Build dependency and function call graphs.
    dependency_graph = build_dependency_graph(
        repository_path,
        analysis
    )

    call_graph = build_call_graph(resolved_calls)

    # 4. Return unified analysis.
    return {
        "summary": {
            "total_functions": len(analysis["definitions"]),
            "total_calls": len(analysis["calls"]),
            "resolved_calls": sum(
                call["resolution"] == "internal"
                for call in resolved_calls
            ),
            "unresolved_calls": sum(
                call["resolution"] != "internal"
                for call in resolved_calls
            ),
            "total_files": len(dependency_graph["nodes"]),
            "total_dependencies": len(dependency_graph["edges"]),
            "unresolved_imports": len(
                dependency_graph["unresolved_imports"]
            ),
            "call_graph_nodes": len(call_graph["nodes"]),
            "call_graph_edges": len(call_graph["edges"])
        },
        "dependency_graph": dependency_graph,
        "call_graph": call_graph,
        "analysis": analysis
    }


def analyze_file_impact(
    repository_path: str,
    target_file: str
):
    result = analyze_codebase(repository_path)

    dependency_graph = result["dependency_graph"]

    return {
        "target_file": target_file,
        "direct_dependents": find_dependents(
            dependency_graph,
            target_file
        ),
        "all_dependents": find_all_dependents(
            dependency_graph,
            target_file
        )
    }


def analyze_function_impact(
    repository_path: str,
    target_function_id: str
):
    result = analyze_codebase(repository_path)

    call_graph = result["call_graph"]

    return {
        "target_function": target_function_id,
        "direct_callers": find_direct_callers(
            call_graph,
            target_function_id
        ),
        "all_callers": find_all_callers(
            call_graph,
            target_function_id
        )
    }
