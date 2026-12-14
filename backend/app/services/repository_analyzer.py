
from pathlib import Path

from app.services.dependency_analyzer import (
    analyze_dependencies,
    analyze_function_calls,
    analyze_function_definitions,
)


IGNORED_DIRECTORIES = {
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".git",
    "site-packages",
    "test_fixtures",
    "dist",
    "build",
    "tests",
    "test",
    "alembic",
    ".pytest_cache",
    ".mypy_cache",
    ".tox",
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
    is_package: bool = False,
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
    all_modules = set()

    python_files = sorted(
        file_path
        for file_path in root.rglob("*.py")
        if not any(
            part in IGNORED_DIRECTORIES
            for part in file_path.relative_to(root).parts
        )
        and not file_path.name.startswith("test_")
        and not file_path.stem.endswith("_test")
        and file_path.name != "conftest.py"
    )

    for file_path in python_files:
        relative_path = str(file_path.relative_to(root))

        try:
            definitions = analyze_function_definitions(str(file_path))
            calls = analyze_function_calls(str(file_path))
            imports = analyze_dependencies(str(file_path))

            module_name = get_module_name(relative_path)
            all_modules.add(module_name)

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
        "modules": sorted(all_modules),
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

    for definition in definitions:
        key = (definition["module"], definition["name"])
        definition_index.setdefault(key, []).append(definition)

        qualified_key = (
            definition["module"],
            definition["qualified_name"],
        )
        qualified_index.setdefault(qualified_key, []).append(definition)

    known_modules = set(analysis.get("modules", []))
    import_maps = {}

    # ----------------------------------
    # Build import maps
    # ----------------------------------

    for item in imports:
        current_file = item["file_path"]
        current_module = item["module_name"]

        import_maps.setdefault(
            current_file,
            {
                "symbols": {},
                "modules": {},
                "classes": {},
            },
        )

        is_package = Path(current_file).name == "__init__.py"

        base_module = resolve_import_module(
            current_module,
            item,
            is_package,
        )

        if item["type"] == "import":
            imported_module = item["module"]

            if not imported_module:
                continue

            local_name = (
                item.get("alias")
                or imported_module.split(".")[0]
            )

            import_maps[current_file]["modules"][local_name] = (
                imported_module
            )

        elif item["type"] == "from_import":
            for imported in item["names"]:
                original_name = imported["name"]

                if original_name == "*":
                    continue

                local_name = imported["alias"] or original_name

                candidate_module = (
                    f"{base_module}.{original_name}"
                    if base_module
                    else original_name
                )

                if candidate_module in known_modules:
                    import_maps[current_file]["modules"][
                        local_name
                    ] = candidate_module
                else:
                    import_maps[current_file]["symbols"][
                        local_name
                    ] = {
                        "module": base_module,
                        "name": original_name,
                    }

    # ----------------------------------
    # Resolve imported class definitions
    # ----------------------------------

    for mappings in import_maps.values():
        for local_name, imported in mappings["symbols"].items():
            key = (
                imported["module"],
                imported["name"],
            )

            matches = definition_index.get(key, [])

            class_matches = [
                definition
                for definition in matches
                if definition["type"] == "class"
            ]

            if len(class_matches) == 1:
                mappings["classes"][local_name] = class_matches[0]

    # ----------------------------------
    # Helper: find enclosing class
    # ----------------------------------

    def find_enclosing_class(call):
        caller = call.get("caller", "")
        caller_module = call["module"]

        parts = caller.split(".")

        for index in range(len(parts) - 1, 0, -1):
            possible_class = ".".join(parts[:index])

            matches = [
                definition
                for definition in qualified_index.get(
                    (caller_module, possible_class),
                    [],
                )
                if definition["type"] == "class"
            ]

            if len(matches) == 1:
                return matches[0]

        return None

    # ----------------------------------
    # Helper: resolve class method
    # ----------------------------------

    def resolve_class_method(class_definition, method_name):
        if not class_definition:
            return None

        class_qualified_name = class_definition["qualified_name"]

        matches = [
            definition
            for definition in definitions
            if definition["module"] == class_definition["module"]
            and definition["type"] in (
                "function",
                "async_function",
            )
            and definition["qualified_name"].rsplit(".", 1)[0]
            == class_qualified_name
            and definition["name"] == method_name
        ]

        return matches[0] if len(matches) == 1 else None

    # ----------------------------------
    # Resolve calls
    # ----------------------------------

    resolved_calls = []

    for call in calls:
        caller_file = call["file_path"]
        caller_module = call["module"]
        callee = call["callee"]

        file_imports = import_maps.get(
            caller_file,
            {
                "symbols": {},
                "modules": {},
                "classes": {},
            },
        )

        symbol_imports = file_imports["symbols"]
        module_imports = file_imports["modules"]
        class_imports = file_imports["classes"]

        target = None

        # ----------------------------------
        # Direct calls
        # ----------------------------------

        if call["call_type"] == "direct":

            imported_symbol = symbol_imports.get(callee)

            if imported_symbol:
                key = (
                    imported_symbol["module"],
                    imported_symbol["name"],
                )

                matches = definition_index.get(key, [])

                if len(matches) == 1:
                    target = matches[0]

            if target is None:
                matches = definition_index.get(
                    (caller_module, callee),
                    [],
                )

                if len(matches) == 1:
                    target = matches[0]

        # ----------------------------------
        # Method and attribute calls
        # ----------------------------------

        elif call["call_type"] == "method_or_attribute":

            receiver_class = call.get("receiver_class")
            method_name = callee.rsplit(".", 1)[-1]

            # 1. self.method() and cls.method()

            if callee.startswith(("self.", "cls.")):
                enclosing_class = find_enclosing_class(call)

                target = resolve_class_method(
                    enclosing_class,
                    method_name,
                )

            # 2. Methods called through instantiated objects

            if target is None and receiver_class:

                class_definition = None

                local_matches = [
                    definition
                    for definition in definition_index.get(
                        (caller_module, receiver_class),
                        [],
                    )
                    if definition["type"] == "class"
                ]

                if len(local_matches) == 1:
                    class_definition = local_matches[0]

                if class_definition is None:
                    class_definition = class_imports.get(receiver_class)

                if class_definition:
                    target = resolve_class_method(
                        class_definition,
                        method_name,
                    )

            # 3. Module-qualified calls

            if target is None:

                for alias, imported_module in sorted(
                    module_imports.items(),
                    key=lambda item: len(item[0]),
                    reverse=True,
                ):
                    prefix = alias + "."

                    if not callee.startswith(prefix):
                        continue

                    function_name = callee[len(prefix):]

                    matches = qualified_index.get(
                        (imported_module, function_name),
                        [],
                    )

                    if not matches:
                        matches = definition_index.get(
                            (imported_module, function_name),
                            [],
                        )

                    if len(matches) == 1:
                        target = matches[0]
                        break

        # ----------------------------------
        # Final resolution metadata
        # ----------------------------------

        resolved_calls.append({
            **call,
            "resolution": "internal" if target else "unresolved",
            "target_file": target["file_path"] if target else None,
            "target_function": (
                target["qualified_name"] if target else None
            ),
            "target_module": target["module"] if target else None,
        })

    return resolved_calls
