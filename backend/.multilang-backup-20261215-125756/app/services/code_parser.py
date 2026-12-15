
import ast
from pathlib import Path


class CodeStructureVisitor(ast.NodeVisitor):

    def __init__(self, source_code: str):
        self.source_code = source_code
        self.symbols = []
        self.imports = []
        self.scope = []

    def _extract_source(self, node):
        return ast.get_source_segment(self.source_code, node)

    def _record_symbol(self, node, symbol_type):
        name = node.name
        qualified_name = ".".join(self.scope + [name])

        arguments = []

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = [
                arg.arg for arg in node.args.args
            ]

        self.symbols.append({
            "name": name,
            "qualified_name": qualified_name,
            "type": symbol_type,
            "start_line": node.lineno,
            "end_line": node.end_lineno,
            "arguments": arguments,
            "docstring": ast.get_docstring(node),
            "source_code": self._extract_source(node)
        })

    def visit_ClassDef(self, node):
        self._record_symbol(node, "class")
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node):
        self._record_symbol(node, "function")
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_AsyncFunctionDef(self, node):
        self._record_symbol(node, "async_function")
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_Import(self, node):
        for alias in node.names:
            self.imports.append({
                "module": alias.name,
                "alias": alias.asname
            })

    def visit_ImportFrom(self, node):
        for alias in node.names:
            self.imports.append({
                "module": node.module,
                "name": alias.name,
                "alias": alias.asname,
                "level": node.level
            })


def parse_python_file(file_path: str):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    source_code = path.read_text(encoding="utf-8")

    syntax_tree = ast.parse(source_code, filename=str(path))

    visitor = CodeStructureVisitor(source_code)
    visitor.visit(syntax_tree)

    return {
        "file_path": str(path),
        "language": "python",
        "imports": visitor.imports,
        "symbols": visitor.symbols
    }
