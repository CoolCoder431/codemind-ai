from pathlib import Path

import pytest

from app.services.code_parser import parse_code_file


CASES = [
    (".js", "export function greet(name) { return name; }", "greet"),
    (".jsx", "export default function App() { return <div />; }", "App"),
    (".ts", "export function greet(name: string): string { return name; }", "greet"),
    (".tsx", "export function App() { return <div />; }", "App"),
    (".java", "public class Greeter { public void greet() {} }", "Greeter"),
]


@pytest.mark.parametrize(("extension", "source", "expected_symbol"), CASES)
def test_tree_sitter_languages_extract_symbols(
    tmp_path: Path,
    extension: str,
    source: str,
    expected_symbol: str,
):
    file_path = tmp_path / f"sample{extension}"
    file_path.write_text(source, encoding="utf-8")

    parsed = parse_code_file(str(file_path))

    assert parsed["symbols"]
    assert expected_symbol in {item["name"] for item in parsed["symbols"]}
    assert parsed["language"] in {
        "javascript", "typescript", "tsx", "java"
    }
