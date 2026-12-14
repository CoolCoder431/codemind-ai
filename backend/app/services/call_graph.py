
# ----------------------------------
# 1. Function Call Resolution
# ----------------------------------

def resolve_internal_calls(
    calls: list[dict],
    definitions: list[dict]
):
    resolved_calls = []

    # Index definitions by function name and qualified name.
    name_index = {}
    qualified_index = {}

    for definition in definitions:
        name_index.setdefault(
            definition["name"], []
        ).append(definition)

        qualified_index.setdefault(
            definition["qualified_name"], []
        ).append(definition)

    for call in calls:
        callee = call["callee"]
        caller_module = call.get("module")

        target = None

        # Preserve cross-file resolution if already available.
        if (
            call.get("resolution") == "internal"
            and call.get("target_file")
        ):
            resolved_calls.append(call)
            continue

        # First check exact qualified-name matches.
        matches = qualified_index.get(callee, [])

        # Then check simple function names.
        if not matches and call["call_type"] == "direct":
            matches = name_index.get(callee, [])

        # For attribute calls such as self.save() or obj.save(),
        # resolve only when the function name is unambiguous.
        elif not matches and call["call_type"] == "method_or_attribute":
            method_name = callee.split(".")[-1]
            matches = name_index.get(method_name, [])

        # Prefer a unique definition in the caller's module.
        if caller_module and matches:
            local_matches = [
                item for item in matches
                if item.get("module") == caller_module
            ]

            if len(local_matches) == 1:
                target = local_matches[0]

        # Resolve globally only when there is exactly one match.
        if target is None and len(matches) == 1:
            target = matches[0]

        resolved_calls.append({
            **call,
            "resolution": (
                "internal" if target else "unresolved"
            ),
            "target_file": (
                target.get("file_path") if target else None
            ),
            "target_function": (
                target.get("qualified_name") if target else None
            ),
            "target_module": (
                target.get("module") if target else None
            )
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

        caller_id = create_function_id(
            caller_file,
            caller
        )

        # Register caller node.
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

            callee_id = create_function_id(
                callee_file,
                callee
            )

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
            "resolution": call.get(
                "resolution", "unresolved"
            )
        })

    return {
        "nodes": list(nodes.values()),
        "edges": edges
    }



# ----------------------------------
# 3. Find Direct Callers
# ----------------------------------

def find_direct_callers(graph: dict, target_function_id: str):
    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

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
    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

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

