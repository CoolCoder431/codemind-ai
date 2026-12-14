
import ast
from pathlib import Path


# ----------------------------------
# 1. Dependency Analyzer
# ----------------------------------

def analyze_dependencies(file_path: str):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    source_code = path.read_text(encoding="utf-8")
    tree = ast.parse(source_code, filename=str(path))

    dependencies = []

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):
            for alias in node.names:
                dependencies.append({
                    "module": alias.name,
                    "type": "import",
                    "alias": alias.asname,
                    "line": node.lineno
                })

        elif isinstance(node, ast.ImportFrom):
            dependencies.append({
                "module": node.module,
                "type": "from_import",
                "level": node.level,
                "line": node.lineno,
                "names": [
                    {
                        "name": alias.name,
                        "alias": alias.asname
                    }
                    for alias in node.names
                ]
            })

    return dependencies


# ----------------------------------
# 2. Function Definition Analyzer
# ----------------------------------

def analyze_function_definitions(file_path: str):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    source_code = path.read_text(encoding="utf-8")
    tree = ast.parse(source_code, filename=str(path))

    definitions = []

    class DefinitionVisitor(ast.NodeVisitor):

        def __init__(self):
            self.scope = []

        def visit_ClassDef(self, node):
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_FunctionDef(self, node):
            definitions.append({
                "name": node.name,
                "qualified_name": ".".join(
                    self.scope + [node.name]
                ),
                "type": "function",
                "line": node.lineno
            })

            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_AsyncFunctionDef(self, node):
            definitions.append({
                "name": node.name,
                "qualified_name": ".".join(
                    self.scope + [node.name]
                ),
                "type": "async_function",
                "line": node.lineno
            })

            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

    visitor = DefinitionVisitor()
    visitor.visit(tree)

    return definitions


# ----------------------------------
# 3. Function Call Analyzer
# ----------------------------------


class FunctionCallVisitor(ast.NodeVisitor):

    def __init__(self):
        self.scope = []
        self.function_stack = []
        self.calls = []
        self.instance_types = {}

    def visit_ClassDef(self, node):
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node):
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node):
        self._visit_function(node)

    def _visit_function(self, node):
        qualified_name = ".".join(
            self.scope + [node.name]
        )

        self.function_stack.append(qualified_name)
        self.instance_types[qualified_name] = {}

        self.generic_visit(node)

        self.function_stack.pop()

    def visit_Assign(self, node):
        if self.function_stack:
            if isinstance(node.value, ast.Call):
                if isinstance(node.value.func, ast.Name):
                    class_name = node.value.func.id

                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            self.instance_types[
                                self.function_stack[-1]
                            ][target.id] = class_name

        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if self.function_stack and isinstance(node.value, ast.Call):
            if isinstance(node.value.func, ast.Name):
                if isinstance(node.target, ast.Name):
                    self.instance_types[
                        self.function_stack[-1]
                    ][node.target.id] = node.value.func.id

        self.generic_visit(node)

    def visit_Call(self, node):
        if self.function_stack:
            func = node.func

            if isinstance(func, ast.Name):
                call_type = "direct"
            elif isinstance(func, ast.Attribute):
                call_type = "method_or_attribute"
            else:
                call_type = "other"

            call_data = {
                "caller": self.function_stack[-1],
                "callee": ast.unparse(func),
                "call_type": call_type,
                "line": node.lineno
            }

            if isinstance(func, ast.Attribute):
                if isinstance(func.value, ast.Name):
                    receiver = func.value.id

                    class_name = self.instance_types[
                        self.function_stack[-1]
                    ].get(receiver)

                    if class_name:
                        call_data["receiver_class"] = class_name

            self.calls.append(call_data)

        self.generic_visit(node)



def analyze_function_calls(file_path: str):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    source_code = path.read_text(encoding="utf-8")
    tree = ast.parse(source_code, filename=str(path))

    visitor = FunctionCallVisitor()
    visitor.visit(tree)

    return visitor.calls
