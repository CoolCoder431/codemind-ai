
from pathlib import Path

from app.services.dependency_analyzer import (
    analyze_dependencies,
    analyze_function_calls,
    analyze_function_definitions
)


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


# ----------------------------------
# 1. Module Name Resolver
# ----------------------------------


def get_module_name(file_path: str):
    path = Path(file_path).with_suffix("")
    parts = list(path.parts)

    if "app" in parts:
        parts = parts[parts.index("app"):]
    else:
        parts = ["app"] + parts

    if parts[-1] == "__init__":
        parts.pop()

    return ".".join(parts)



def resolve_import_module(
    current_module: str,
    dependency: dict,
    is_package: bool = False
):
    module = dependency.get("module")
    level = dependency.get("level", 0)

    if level == 0:
        return module or ""

    package_parts = (
        current_module.split(".")
        if is_package
        else current_module.split(".")[:-1]
    )

    remove_count = level - 1

    if remove_count > len(package_parts):
        return ""

    if remove_count:
        package_parts = package_parts[:-remove_count]

    if module:
        package_parts.extend(module.split("."))

    return ".".join(package_parts)


# ----------------------------------
# 2. Repository Analyzer
# ----------------------------------

def analyze_repository(repository_path: str):
    root = Path(repository_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository directory does not exist")

    all_definitions = []
    all_calls = []
    all_imports = []
    all_modules = []

    python_files = sorted(
        file_path
        for file_path in root.rglob("*.py")
        if not any(
            part in IGNORED_DIRECTORIES
            for part in file_path.relative_to(root).parts
        )
    )

    for file_path in python_files:
        relative_path = str(file_path.relative_to(root))

        try:
            definitions = analyze_function_definitions(str(file_path))
            calls = analyze_function_calls(str(file_path))
            imports = analyze_dependencies(str(file_path))

            module_name = get_module_name(relative_path)

            all_modules.append(module_name)

            for definition in definitions:
                definition["file_path"] = relative_path
                definition["module"] = module_name

            for call in calls:
                call["file_path"] = relative_path
                call["module"] = module_name

            for item in imports:
                item["file_path"] = relative_path
                item["module_name"] = module_name

            all_definitions.extend(definitions)
            all_calls.extend(calls)
            all_imports.extend(imports)

        except (SyntaxError, UnicodeDecodeError, OSError):
            continue

    return {
        "definitions": all_definitions,
        "calls": all_calls,
        "imports": all_imports,
        "modules": all_modules
    }


# ----------------------------------
# 3. Repository-Wide Call Resolver
# ----------------------------------

def resolve_repository_calls(analysis: dict):

    definitions = analysis["definitions"]
    calls = analysis["calls"]
    imports = analysis["imports"]

    definition_index = {}
    qualified_index = {}

    # Index function definitions.
    for definition in definitions:
        key = (
            definition["module"],
            definition["name"]
        )

        definition_index.setdefault(key, []).append(definition)

        qualified_key = (
            definition["module"],
            definition["qualified_name"]
        )

        qualified_index.setdefault(
            qualified_key, []
        ).append(definition)

    known_modules = set(analysis.get("modules", []))

    import_maps = {}

    # ----------------------------------
    # Build import maps for every file.
    # ----------------------------------

    for item in imports:
        current_file = item["file_path"]
        current_module = item["module_name"]

        import_maps.setdefault(current_file, {
            "symbols": {},
            "modules": {}
        })

        is_package = (
            Path(current_file).name == "__init__.py"
        )

        base_module = resolve_import_module(
            current_module,
            item,
            is_package
        )

        if item["type"] == "import":

            imported_module = item["module"]

            if not imported_module:
                continue

            alias = item.get("alias")

            # Python's import binding behavior.
            local_name = (
                alias
                if alias
                else imported_module.split(".")[0]
            )

            import_maps[current_file]["modules"][local_name] = (
                imported_module
            )

        elif item["type"] == "from_import":

            for imported in item["names"]:
                original_name = imported["name"]

                if original_name == "*":
                    continue

                local_name = (
                    imported["alias"] or original_name
                )

                candidate_module = (
                    f"{base_module}.{original_name}"
                    if base_module
                    else original_name
                )

                # Check whether the imported name is a module.
                if candidate_module in known_modules:
                    import_maps[current_file]["modules"][
                        local_name
                    ] = candidate_module

                else:
                    import_maps[current_file]["symbols"][
                        local_name
                    ] = {
                        "module": base_module,
                        "name": original_name
                    }

    # ----------------------------------
    # Resolve individual function calls.
    # ----------------------------------

    resolved_calls = []

    for call in calls:
        caller_file = call["file_path"]
        caller_module = call["module"]
        callee = call["callee"]

        file_imports = import_maps.get(
            caller_file,
            {"symbols": {}, "modules": {}}
        )

        symbol_imports = file_imports["symbols"]
        module_imports = file_imports["modules"]

        target = None

        # Case 1: Direct function call.
        if call["call_type"] == "direct":

            imported_symbol = symbol_imports.get(callee)

            if imported_symbol:
                key = (
                    imported_symbol["module"],
                    imported_symbol["name"]
                )

                matches = definition_index.get(key, [])

                if len(matches) == 1:
                    target = matches[0]

            # Check functions defined in the same module.
            if target is None:
                matches = definition_index.get(
                    (caller_module, callee),
                    []
                )

                if len(matches) == 1:
                    target = matches[0]

        # Case 2: Module-qualified function call.

        # Case 2: Class-instance method call.
        
        # Case 2: Method, attribute, and module-qualified calls.
        elif call["call_type"] == "method_or_attribute":

            # Class-instance method resolution.
            receiver_class = call.get("receiver_class")

            if receiver_class:
                method_name = callee.rsplit(".", 1)[-1]

                matches = [
                    definition
                    for definition in definitions
                    if definition["name"] == method_name
                    and definition["file_path"] == call["file_path"]
                    and definition["qualified_name"].startswith(
                        receiver_class + "."
                    )
                ]

                if len(matches) == 1:
                    target = matches[0]

            # Module-qualified function resolution.
            if target is None:
                for alias, imported_module in sorted(
                    module_imports.items(),
                    key=lambda item: len(item[0]),
                    reverse=True
                ):
                    prefix = alias + "."

                    if not callee.startswith(prefix):
                        continue

                    function_name = callee[len(prefix):]

                    key = (
                        imported_module,
                        function_name
                    )

                    matches = qualified_index.get(key, [])

                    if not matches:
                        matches = definition_index.get(
                            (imported_module, function_name),
                            []
                        )

                    if len(matches) == 1:
                        target = matches[0]
                        break


        resolved_calls.append({
            **call,
            "resolution": (
                "internal" if target else "unresolved"
            ),
            "target_file": (
                target["file_path"] if target else None
            ),
            "target_function": (
                target["qualified_name"] if target else None
            ),
            "target_module": (
                target["module"] if target else None
            )
        })

    return resolved_calls
