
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
                    "line": node.lineno,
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
                        "alias": alias.asname,
                    }
                    for alias in node.names
                ],
            })

    return dependencies


# ----------------------------------
# 2. Definition Analyzer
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
            qualified_name = ".".join(
                self.scope + [node.name]
            )

            definitions.append({
                "name": node.name,
                "qualified_name": qualified_name,
                "type": "class",
                "line": node.lineno,
            })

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
                "line": node.lineno,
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
                "line": node.lineno,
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

        decorators = node.decorator_list
        node.decorator_list = []

        try:
            self.generic_visit(node)
        finally:
            node.decorator_list = decorators
            self.function_stack.pop()

    def _get_instance_class(self, value):
        if not isinstance(value, ast.Call):
            return None

        if isinstance(value.func, ast.Name):
            return value.func.id

        if isinstance(value.func, ast.Attribute):
            return ast.unparse(value.func)

        return None

    def _get_current_instances(self):
        if not self.function_stack:
            return None

        return self.instance_types[self.function_stack[-1]]

    def _get_target_name(self, target):
        if isinstance(target, ast.Name):
            return target.id

        if (
            isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == "self"
        ):
            return ast.unparse(target)

        return None

    def _update_instance(self, target, value):
        instances = self._get_current_instances()

        if instances is None:
            return

        target_name = self._get_target_name(target)

        if target_name is None:
            return

        class_name = self._get_instance_class(value)

        if class_name:
            instances[target_name] = class_name
        else:
            instances.pop(target_name, None)

    def visit_Assign(self, node):
        if self.function_stack:
            for target in node.targets:
                self._update_instance(target, node.value)

        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if self.function_stack:
            self._update_instance(node.target, node.value)

        self.generic_visit(node)

    def visit_Call(self, node):
        if self.function_stack:
            func = node.func

            if isinstance(func, ast.Name):
                call_type = "direct"
                callee_name = func.id

            elif isinstance(func, ast.Attribute):
                call_type = "method_or_attribute"
                callee_name = ast.unparse(func)

            else:
                call_type = "other"
                callee_name = ast.unparse(func)

            call_data = {
                "caller": self.function_stack[-1],
                "callee": callee_name,
                "call_type": call_type,
                "line": node.lineno,
                "resolution": "unresolved",
                "target_file": None,
                "target_function": None,
                "target_module": None,
            }

            if isinstance(func, ast.Attribute):
                receiver = ast.unparse(func.value)
                instances = self._get_current_instances()

                class_name = instances.get(receiver)

                if class_name:
                    call_data["receiver_class"] = class_name

            self.calls.append(call_data)

        self.generic_visit(node)

# ----------------------------------
# 4. Public Call Analyzer
# ----------------------------------

def analyze_function_calls(file_path: str):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    source_code = path.read_text(encoding="utf-8")
    tree = ast.parse(source_code, filename=str(path))

    visitor = FunctionCallVisitor()
    visitor.visit(tree)

    return visitor.calls
