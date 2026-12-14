
# ----------------------------------
# 1. Function Call Resolution
# ----------------------------------

def resolve_internal_calls(
    calls: list[dict],
    definitions: list[dict]
):
    resolved_calls = []

    name_index = {}
    qualified_index = {}

    for definition in definitions:
        name_index.setdefault(definition["name"], []).append(definition)
        qualified_index.setdefault(
            definition["qualified_name"], []
        ).append(definition)

    for call in calls:
        callee = call["callee"]
        caller_module = call.get("module")

        target = None

        if (
            call.get("resolution") == "internal"
            and call.get("target_file")
        ):
            resolved_calls.append(call)
            continue

        matches = qualified_index.get(callee, [])

        if not matches and call["call_type"] == "direct":
            matches = name_index.get(callee, [])

        elif not matches and call["call_type"] == "method_or_attribute":
            method_name = callee.split(".")[-1]
            matches = name_index.get(method_name, [])

        if caller_module and matches:
            local_matches = [
                item for item in matches
                if item.get("module") == caller_module
            ]

            if len(local_matches) == 1:
                target = local_matches[0]

        if target is None and len(matches) == 1:
            target = matches[0]

        resolved_calls.append({
            **call,
            "resolution": "internal" if target else "unresolved",
            "target_file": target.get("file_path") if target else None,
            "target_function": (
                target.get("qualified_name") if target else None
            ),
            "target_module": target.get("module") if target else None
        })

    return resolved_calls


# ----------------------------------
# 2. Build Function Call Graph
# ----------------------------------

def build_call_graph(calls: list[dict]):

    nodes = {}
    edges = []

    def create_function_id(file_path, function_name):
        if file_path:
            return f"{file_path}::{function_name}"
        return function_name

    for call in calls:
        caller = call["caller"]
        caller_file = call.get("file_path")

        caller_id = create_function_id(caller_file, caller)

        nodes[caller_id] = {
            "id": caller_id,
            "name": caller,
            "file_path": caller_file,
            "module": call.get("module"),
            "type": "function"
        }

        is_internal = (
            call.get("resolution") == "internal"
            and call.get("target_function")
        )

        if is_internal:
            callee = call["target_function"]
            callee_file = call.get("target_file")
            callee_module = call.get("target_module")

            callee_id = create_function_id(callee_file, callee)

            nodes[callee_id] = {
                "id": callee_id,
                "name": callee,
                "file_path": callee_file,
                "module": callee_module,
                "type": "function"
            }

        else:
            callee = call["callee"]
            callee_id = callee

            if callee_id not in nodes:
                nodes[callee_id] = {
                    "id": callee_id,
                    "name": callee,
                    "file_path": None,
                    "module": None,
                    "type": "unresolved"
                }

        edges.append({
            "source": caller_id,
            "target": callee_id,
            "line": call["line"],
            "call_type": call["call_type"],
            "resolution": call.get("resolution", "unresolved")
        })

    return {
        "nodes": list(nodes.values()),
        "edges": edges
    }


# ----------------------------------
# 3. Find Direct Callers
# ----------------------------------

def find_direct_callers(graph: dict, target_function_id: str):
    nodes = {node["id"]: node for node in graph["nodes"]}
    callers = []

    for edge in graph["edges"]:
        if edge["target"] == target_function_id:
            caller = nodes.get(edge["source"])

            if caller:
                callers.append({
                    "function_id": caller["id"],
                    "function": caller["name"],
                    "file_path": caller["file_path"],
                    "line": edge["line"]
                })

    return callers


# ----------------------------------
# 4. Find All Callers (DFS)
# ----------------------------------

def find_all_callers(graph: dict, target_function_id: str):
    nodes = {node["id"]: node for node in graph["nodes"]}

    visited = {target_function_id}
    result = []
    stack = [(target_function_id, 0)]

    while stack:
        current_id, depth = stack.pop()

        for edge in graph["edges"]:
            if edge["target"] != current_id:
                continue

            caller_id = edge["source"]

            if caller_id in visited:
                continue

            visited.add(caller_id)
            caller = nodes.get(caller_id)

            if not caller:
                continue

            result.append({
                "function_id": caller_id,
                "function": caller["name"],
                "file_path": caller["file_path"],
                "line": edge["line"],
                "distance": depth + 1
            })

            stack.append((caller_id, depth + 1))

    return result


# ----------------------------------
# 5. Forward Execution Flow Tracing
# ----------------------------------

def trace_execution_flow(
    graph: dict,
    start_function_id: str,
    max_depth: int = 5,
    max_nodes: int = 100
):
    """Build a bounded, cycle-safe call tree."""

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    if start_function_id not in nodes:
        raise ValueError("Function not found in call graph")

    adjacency = {}

    for edge in graph["edges"]:
        adjacency.setdefault(edge["source"], []).append(edge)

    for edges in adjacency.values():
        edges.sort(key=lambda edge: edge.get("line", 0))

    total_nodes = 0
    truncated = False

    def trace_node(function_id, depth, path, call_line=None):
        nonlocal total_nodes, truncated

        current = nodes[function_id]
        total_nodes += 1

        result = {
            "function_id": function_id,
            "function": current["name"],
            "file_path": current.get("file_path"),
            "module": current.get("module"),
            "call_line": call_line,
            "resolution": "internal",
            "cycle": False,
            "truncated": False,
            "children": []
        }

        outgoing = adjacency.get(function_id, [])

        if not outgoing:
            return result

        if depth >= max_depth:
            result["truncated"] = True
            truncated = True
            return result

        for edge in outgoing:
            target_id = edge["target"]
            target = nodes.get(target_id)

            if not target:
                continue

            if total_nodes >= max_nodes:
                result["truncated"] = True
                truncated = True
                break

            resolution = edge.get("resolution", "unresolved")

            if target_id in path:
                child = {
                    "function_id": target_id,
                    "function": target["name"],
                    "file_path": target.get("file_path"),
                    "module": target.get("module"),
                    "call_line": edge.get("line"),
                    "resolution": resolution,
                    "cycle": True,
                    "truncated": False,
                    "children": []
                }
            else:
                child = trace_node(
                    target_id,
                    depth + 1,
                    path | {target_id},
                    edge.get("line")
                )
                child["resolution"] = resolution

            result["children"].append(child)

        return result

    root = trace_node(start_function_id, 0, {start_function_id})

    return {
        "start_function": start_function_id,
        "max_depth": max_depth,
        "max_nodes": max_nodes,
        "total_nodes": total_nodes,
        "truncated": truncated,
        "execution_tree": root
    }
