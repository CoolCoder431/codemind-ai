
from collections import Counter

from app.services.repository_analyzer import (
    analyze_repository,
    resolve_repository_calls,
)

from app.services.dependency_graph import (
    build_dependency_graph,
    find_dependents,
    find_all_dependents,
)

from app.services.call_graph import (
    build_call_graph,
    find_direct_callers,
    find_all_callers,
)


# ----------------------------------
# 1. Codebase Analysis
# ----------------------------------

def analyze_codebase(repository_path: str):

    # Analyze repository files.
    analysis = analyze_repository(repository_path)

    # Resolve internal function and method calls.
    resolved_calls = resolve_repository_calls(analysis)

    # Separate resolved and unresolved calls.
    unresolved = [
        call
        for call in resolved_calls
        if call.get("resolution") != "internal"
    ]

    resolved = [
        call
        for call in resolved_calls
        if call.get("resolution") == "internal"
    ]

    # Count actual functions, excluding class definitions.
    total_functions = sum(
        definition["type"] in ("function", "async_function")
        for definition in analysis["definitions"]
    )

    total_classes = sum(
        definition["type"] == "class"
        for definition in analysis["definitions"]
    )

    # Unresolved call diagnostics.
    unresolved_call_types = Counter(
        call["call_type"]
        for call in unresolved
    )

    unresolved_by_file = Counter(
        call["file_path"]
        for call in unresolved
    )

    diagnostics = {
        "call_types": dict(unresolved_call_types),

        "unresolved_by_file": dict(unresolved_by_file),

        "samples": unresolved[:40],

        "resolved_samples": resolved[:20],

        "resolution_rate": round(
            len(resolved) / len(resolved_calls) * 100,
            2
        ) if resolved_calls else 0,
    }

    # Build dependency graph.
    dependency_graph = build_dependency_graph(
        repository_path,
        analysis,
    )

    # Build call graph.
    call_graph = build_call_graph(resolved_calls)

    # Unified analysis response.
    return {
        "summary": {
            "total_functions": total_functions,
            "total_classes": total_classes,
            "total_calls": len(analysis["calls"]),
            "resolved_calls": len(resolved),
            "unresolved_calls": len(unresolved),
            "resolution_rate": diagnostics["resolution_rate"],
            "total_files": len(dependency_graph["nodes"]),
            "total_dependencies": len(dependency_graph["edges"]),
            "unresolved_imports": len(
                dependency_graph["unresolved_imports"]
            ),
            "call_graph_nodes": len(call_graph["nodes"]),
            "call_graph_edges": len(call_graph["edges"]),
        },

        "dependency_graph": dependency_graph,

        "call_graph": call_graph,

        "analysis": analysis,

        "diagnostics": diagnostics,
    }


# ----------------------------------
# 2. File Impact Analysis
# ----------------------------------

def analyze_file_impact(
    repository_path: str,
    target_file: str,
):

    result = analyze_codebase(repository_path)

    dependency_graph = result["dependency_graph"]

    return {
        "target_file": target_file,

        "direct_dependents": find_dependents(
            dependency_graph,
            target_file,
        ),

        "all_dependents": find_all_dependents(
            dependency_graph,
            target_file,
        ),
    }


# ----------------------------------
# 3. Function Impact Analysis
# ----------------------------------

def analyze_function_impact(
    repository_path: str,
    target_function_id: str,
):

    result = analyze_codebase(repository_path)

    call_graph = result["call_graph"]

    return {
        "target_function": target_function_id,

        "direct_callers": find_direct_callers(
            call_graph,
            target_function_id,
        ),

        "all_callers": find_all_callers(
            call_graph,
            target_function_id,
        ),
    }
