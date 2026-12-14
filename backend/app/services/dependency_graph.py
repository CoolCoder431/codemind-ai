
from pathlib import Path

from app.services.repository_analyzer import get_module_name


IGNORED_DIRECTORIES = {
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".git",
    "site-packages",
    "dist",
    "build",
    "tests",
    "test"
}


def resolve_import_module(
    current_module: str,
    dependency: dict,
    is_package: bool = False
):
    module = dependency.get("module")
    level = dependency.get("level", 0)

    # Handle absolute imports.
    if level == 0:
        return module or ""

    # Determine the current package.
    package_parts = (
        current_module.split(".")
        if is_package
        else current_module.split(".")[:-1]
    )

    # Move upward according to relative import level.
    remove_count = level - 1

    if remove_count > len(package_parts):
        return ""

    if remove_count:
        package_parts = package_parts[:-remove_count]

    if module:
        package_parts.extend(module.split("."))

    return ".".join(package_parts)


def build_dependency_graph(repository_path: str, analysis: dict):
    root = Path(repository_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository directory does not exist")

    module_index = {}

    # Discover Python modules while ignoring generated/vendor directories.
    for file_path in root.rglob("*.py"):
        relative_path = file_path.relative_to(root)

        if any(
            part in IGNORED_DIRECTORIES
            for part in relative_path.parts
        ):
            continue

        relative_path = str(relative_path)
        module_name = get_module_name(relative_path)

        module_index[module_name] = relative_path

    nodes = [
        {
            "id": relative_path,
            "module": module_name,
            "type": "file"
        }
        for module_name, relative_path in sorted(module_index.items())
    ]

    edges = []
    unresolved_imports = []
    seen_edges = set()

    for dependency in analysis["imports"]:
        source_file = dependency["file_path"]
        current_module = dependency["module_name"]

        is_package = Path(source_file).name == "__init__.py"

        base_module = resolve_import_module(
            current_module=current_module,
            dependency=dependency,
            is_package=is_package
        )

        target_modules = []

        if dependency["type"] == "import":
            if base_module in module_index:
                target_modules.append(base_module)

        elif dependency["type"] == "from_import":
            for imported in dependency["names"]:
                imported_name = imported["name"]

                # Check whether the imported name is a submodule.
                candidate = (
                    f"{base_module}.{imported_name}"
                    if base_module
                    else imported_name
                )

                if candidate in module_index:
                    target_modules.append(candidate)

                # Otherwise, the symbol may belong to the base module.
                elif base_module in module_index:
                    target_modules.append(base_module)

        target_modules = sorted(set(target_modules))

        if not target_modules:
            unresolved_imports.append({
                "source": source_file,
                "module": base_module,
                "import_type": dependency["type"],
                "line": dependency["line"]
            })
            continue

        for target_module in target_modules:
            target_file = module_index[target_module]

            edge_key = (source_file, target_file)

            if edge_key in seen_edges:
                continue

            seen_edges.add(edge_key)

            edges.append({
                "source": source_file,
                "target": target_file,
                "source_module": current_module,
                "target_module": target_module,
                "import_type": dependency["type"],
                "imported_names": dependency.get("names", []),
                "line": dependency["line"]
            })

    return {
        "nodes": nodes,
        "edges": edges,
        "unresolved_imports": unresolved_imports
    }


def find_dependents(graph: dict, target_file: str):
    dependents = []

    for edge in graph["edges"]:
        if edge["target"] == target_file:
            dependents.append({
                "file": edge["source"],
                "line": edge["line"]
            })

    return dependents


def find_all_dependents(graph: dict, target_file: str):
    visited = set()
    result = []
    stack = [target_file]

    while stack:
        current = stack.pop()

        for edge in graph["edges"]:
            if edge["target"] == current:
                dependent = edge["source"]

                if dependent not in visited:
                    visited.add(dependent)
                    result.append(dependent)
                    stack.append(dependent)

    return result
