import ast
import sys
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "src"
ALLOWED_LAYERS = {
    "domain": {"domain"},
    "application": {"domain", "application"},
    "infrastructure": {"domain", "application", "infrastructure"},
    "presentation": {"domain", "application", "presentation"},
}
DOMAIN_TYPES = {"page", "page_id", "exceptions"}
RUNTIME_LIBRARIES = {
    "flask",
    "flask_wtf",
    "frontmatter",
    "mistune",
    "typer",
    "wtforms",
    "yaml",
}


def imported_names(
    source: str, package: str, *, runtime_only: bool = False
) -> set[str]:
    tree = ast.parse(source)
    type_only = {
        child
        for node in ast.walk(tree)
        if isinstance(node, ast.If)
        and isinstance(node.test, ast.Name)
        and node.test.id == "TYPE_CHECKING"
        for statement in node.body
        for child in ast.walk(statement)
    }
    imports: set[str] = set()
    for node in ast.walk(tree):
        if runtime_only and node in type_only:
            continue
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            imports.update(f"{base}.{alias.name}" for alias in node.names)
    return imports


def import_violations(file: Path, imports: set[str]) -> list[str]:
    layer = file.parts[1] if len(file.parts) > 2 else ""
    bootstrap = file == Path("simplewiki", "bootstrap.py")
    violations = []
    for name in sorted(imports):
        root, *parts = name.split(".")
        if root == "simplewiki":
            target = parts[0] if parts else ""
            if bootstrap:
                continue
            if target not in ALLOWED_LAYERS.get(layer, set()):
                rule = f"{layer or 'package root'} cannot import {target!r}"
            elif layer == "presentation" and target == "domain":
                if len(parts) >= 2 and parts[1] in DOMAIN_TYPES:
                    continue
                rule = "Presentation may only import Domain types and exceptions"
            elif layer == "infrastructure" and target == "application":
                if len(parts) >= 2 and parts[1] in {"ports", "dtos"}:
                    continue
                rule = "Infrastructure may only import Application ports and DTOs"
            else:
                continue
        elif root in sys.stdlib_module_names:
            continue
        elif layer in {"domain", "application"}:
            rule = f"{layer} may only use the standard library outside SimpleWiki"
        elif root in RUNTIME_LIBRARIES:
            continue
        else:
            rule = "only locked runtime libraries are allowed outside SimpleWiki"
        violations.append(f"{file}: forbidden import {name!r}: {rule}")
    return violations


def test_architecture() -> None:
    modules: dict[str, set[str]] = {}
    violations: list[str] = []
    for path in sorted((SOURCE / "simplewiki").rglob("*.py")):
        file = path.relative_to(SOURCE)
        package = ".".join(file.parts[:-1])
        module = package if file.stem == "__init__" else f"{package}.{file.stem}"
        source = path.read_text(encoding="utf-8")
        modules[module] = imported_names(source, package, runtime_only=True)
        violations.extend(import_violations(file, imported_names(source, package)))
    assert not violations, "\n".join(violations)

    graph: TopologicalSorter[str] = TopologicalSorter()
    for module, imports in modules.items():
        graph.add(module)
        for name in imports:
            while name and name not in modules:
                name = name.rpartition(".")[0]
            if name:
                graph.add(module, name)
    try:
        tuple(graph.static_order())
    except CycleError as error:
        pytest.fail(f"Import cycle: {' -> '.join(error.args[1])}")


@pytest.mark.parametrize(
    "source",
    ["import simplewiki.infrastructure", "from .. import infrastructure"],
)
def test_checker_reports_forbidden_import(source: str) -> None:
    file = Path("simplewiki", "domain", "example.py")
    imports = imported_names(source, "simplewiki.domain")
    assert import_violations(file, imports) == [
        f"{file}: forbidden import 'simplewiki.infrastructure': "
        "domain cannot import 'infrastructure'"
    ]
