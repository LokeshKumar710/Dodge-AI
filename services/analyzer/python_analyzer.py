
from __future__ import annotations

import ast
from typing import Any


def analyse_python(path: str, source: str) -> dict[str, Any]:
    """Return a structured symbol dict for a single Python file."""
    result: dict[str, Any] = {
        "path": path,
        "language": "python",
        "module_docstring": "",
        "functions": [],
        "classes": [],
        "constants": [],
        "imports": [],
    }

    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        print(f"Syntax error in {path}: {exc}")
        result["parse_error"] = str(exc)
        return result

    # Module docstring
    result["module_docstring"] = ast.get_docstring(tree) or ""

    for node in ast.iter_child_nodes(tree):
        # ── Imports ────────────────────────────────────────────────────
        if isinstance(node, ast.Import):
            for alias in node.names:
                result["imports"].append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                result["imports"].append(f"{module}.{alias.name}")

        # ── Top-level functions ────────────────────────────────────────
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result["functions"].append(_extract_function(node))

        # ── Classes ────────────────────────────────────────────────────
        elif isinstance(node, ast.ClassDef):
            result["classes"].append(_extract_class(node))

        # ── Constants / module-level assignments ───────────────────────
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for name in _extract_assign_names(node):
                result["constants"].append(name)

    return result


# ── Helpers ────────────────────────────────────────────────────────────────────

def _extract_function(node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, Any]:
    decorators = [_unparse(d) for d in node.decorator_list]
    args = _extract_args(node.args)
    return_ann = _unparse(node.returns) if node.returns else ""
    return {
        "name": node.name,
        "is_async": isinstance(node, ast.AsyncFunctionDef),
        "decorators": decorators,
        "args": args,
        "return_annotation": return_ann,
        "docstring": ast.get_docstring(node) or "",
        "lineno": node.lineno,
    }


def _extract_class(node: ast.ClassDef) -> dict[str, Any]:
    bases = [_unparse(b) for b in node.bases]
    methods = []
    class_vars = []

    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.append(_extract_function(child))
        elif isinstance(child, (ast.Assign, ast.AnnAssign)):
            for name in _extract_assign_names(child):
                class_vars.append(name)

    return {
        "name": node.name,
        "bases": bases,
        "docstring": ast.get_docstring(node) or "",
        "methods": methods,
        "class_vars": class_vars,
        "lineno": node.lineno,
    }


def _extract_args(args: ast.arguments) -> list[dict[str, str]]:
    all_args = (
        args.posonlyargs + args.args + args.kwonlyargs
        + ([args.vararg] if args.vararg else [])
        + ([args.kwarg] if args.kwarg else [])
    )
    return [
        {"name": arg.arg, "annotation": _unparse(arg.annotation) if arg.annotation else ""}
        for arg in all_args
    ]


def _extract_assign_names(node: ast.Assign | ast.AnnAssign) -> list[str]:
    names: list[str] = []
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        names.append(node.target.id)
    elif isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name):
                names.append(target.id)
    return names


def _unparse(node: ast.expr | None) -> str:
    if node is None:
        return ""
    return ast.unparse(node)
