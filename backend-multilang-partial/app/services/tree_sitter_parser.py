"""Tree-sitter parsing adapter for JavaScript, JSX, TypeScript, TSX and Java.

The output deliberately matches the normalized structure returned by the
existing Python AST parser so the ingestion/chunking pipeline can be shared.
"""

from functools import lru_cache
from pathlib import Path

from tree_sitter_language_pack import Pack


@lru_cache(maxsize=1)
def _pack():
    return Pack.new()


@lru_cache(maxsize=5)
def _parser(language: str):
    # The package downloads and caches a grammar on first use when it is not
    # already available locally.
    return _pack().parser(language)


CLASS_TYPES = {
    "class_declaration",
    "class_definition",
    "interface_declaration",
    "enum_declaration",
    "record_declaration",
    "annotation_type_declaration",
}

FUNCTION_TYPES = {
    "function_declaration",
    "generator_function_declaration",
    "method_definition",
    "method_declaration",
    "constructor_declaration",
    "function_definition",
}

TYPE_TYPES = {
    "type_alias_declaration",
    "type_definition",
    "struct_declaration",
}

IMPORT_TYPES = {
    "import_statement",
    "import_declaration",
    "package_import",
}


def _node_text(node, source: bytes) -> str:
    return source[node.start_byte():node.end_byte()].decode("utf-8", errors="replace")


def _field(node, name):
    try:
        return node.child_by_field_name(name)
    except (AttributeError, TypeError):
        return None


def _first_identifier(node):
    if node is None:
        return None
    identifier_types = {
        "identifier", "type_identifier", "property_identifier",
        "field_identifier", "name",
    }
    if node.kind() in identifier_types:
        return node
    for child in _children(node):
        found = _first_identifier(child)
        if found is not None:
            return found
    return None


def _children(node):
    return [node.named_child(index) for index in range(node.named_child_count())]


def _arguments(node, source: bytes) -> list[str]:
    params = _field(node, "parameters")
    if params is None:
        params = _field(node, "parameter")
    if params is None:
        return []

    result = []
    for child in _children(params):
        if child.kind() in {"(", ")", ",", "formal_parameters"}:
            continue
        identifier = _field(child, "name") or _field(child, "pattern")
        if identifier is None:
            identifier = _first_identifier(child)
        if identifier is not None:
            name = _node_text(identifier, source).strip()
            if name and name not in result:
                result.append(name)
    return result


def parse_tree_sitter_file(file_path: str, language: str) -> dict:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    source_text = path.read_text(encoding="utf-8")
    source = source_text.encode("utf-8")
    parser = _parser(language)
    tree = parser.parse(source_text)

    if tree is None:
        raise ValueError(f"Tree-sitter could not parse {path}")

    symbols = []
    imports = []

    def visit(node, scope):
        node_type = node.kind()
        next_scope = scope

        if node_type in IMPORT_TYPES:
            imports.append({
                "module": _node_text(node, source).strip(),
                "language": language,
            })

        symbol_node = None
        symbol_type = None
        argument_node = node
        name_node = _field(node, "name")

        if node_type in CLASS_TYPES:
            symbol_node = node
            symbol_type = (
                "interface" if node_type in {
                    "interface_declaration", "annotation_type_declaration"
                } else "enum" if node_type == "enum_declaration" else "class"
            )
        elif node_type in FUNCTION_TYPES:
            symbol_node = node
            symbol_type = "function"
        elif node_type in TYPE_TYPES:
            symbol_node = node
            symbol_type = "type"
        elif node_type == "variable_declarator":
            value_node = _field(node, "value")
            if value_node is not None and value_node.kind() in {
                "arrow_function", "function_expression", "generator_function",
            }:
                symbol_node = node
                argument_node = value_node
                symbol_type = "function"
                name_node = _field(node, "name")

        if symbol_node is not None:
            if name_node is None:
                name_node = _first_identifier(symbol_node)
            name = (
                _node_text(name_node, source).strip()
                if name_node is not None
                else f"anonymous_{symbol_node.start_position().row + 1}"
            )
            qualified_name = ".".join(scope + [name])
            start_line = symbol_node.start_position().row + 1
            end_line = symbol_node.end_position().row + 1
            source_code = _node_text(symbol_node, source)

            symbols.append({
                "name": name,
                "qualified_name": qualified_name,
                "type": symbol_type,
                "start_line": start_line,
                "end_line": end_line,
                "arguments": _arguments(argument_node, source)
                    if symbol_type == "function" else [],
                "docstring": None,
                "source_code": source_code,
            })

            if symbol_type in {"class", "function"}:
                next_scope = scope + [name]

        for child in _children(node):
            visit(child, next_scope)

    visit(tree.root_node(), [])

    return {
        "file_path": str(path),
        "language": language,
        "imports": imports,
        "symbols": symbols,
    }
