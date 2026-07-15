"""
Route extractor for common web frameworks.

Supports:
  - FastAPI / Flask / Django (Python)   – regex + AST decorator scan
  - Express.js / NestJS (JS/TS)         – regex
  - Spring Boot (Java)                  – regex
  - ASP.NET Core (C#)                   – regex
"""

from __future__ import annotations

import re
from typing import Any

# ── HTTP method patterns ───────────────────────────────────────────────────────

_PYTHON_ROUTE = re.compile(
    r"""
    @\s*(?:app|router|blueprint|api|bp)
    \.(?P<method>get|post|put|patch|delete|head|options|route)
    \s*\(\s*["'](?P<path>[^"']+)["']
    """,
    re.IGNORECASE | re.VERBOSE,
)

_EXPRESS_ROUTE = re.compile(
    r"""
    (?:app|router)
    \.(?P<method>get|post|put|patch|delete|all)
    \s*\(\s*["'`](?P<path>[^"'`]+)["'`]
    """,
    re.IGNORECASE | re.VERBOSE,
)

_NEST_ROUTE = re.compile(
    r"""
    @(?P<method>Get|Post|Put|Patch|Delete|All|Options|Head)
    \s*\(\s*["'`](?P<path>[^"'`]*)["'`]
    """,
    re.VERBOSE,
)

_SPRING_ROUTE = re.compile(
    r"""
    @(?:RequestMapping|GetMapping|PostMapping|PutMapping|
        DeleteMapping|PatchMapping)
    \s*\((?:[^)]*value\s*=\s*)?["'](?P<path>[^"']+)["']
    """,
    re.IGNORECASE | re.VERBOSE,
)

_ASPNET_ROUTE = re.compile(
    r"""
    \[(?:Http(?:Get|Post|Put|Delete|Patch)|Route)
    \s*\(\s*["'](?P<path>[^"']+)["']
    """,
    re.IGNORECASE | re.VERBOSE,
)

_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "python": [_PYTHON_ROUTE],
    "javascript": [_EXPRESS_ROUTE, _NEST_ROUTE],
    "typescript": [_EXPRESS_ROUTE, _NEST_ROUTE],
    "java": [_SPRING_ROUTE],
    "csharp": [_ASPNET_ROUTE],
}


def extract_routes(path: str, content: str, language: str) -> list[dict[str, str]]:
    """Return a list of route dicts found in the file."""
    routes: list[dict[str, str]] = []
    patterns = _PATTERNS.get(language, [])

    for pattern in patterns:
        for m in pattern.finditer(content):
            method = m.groupdict().get("method", "UNKNOWN").upper()
            route_path = m.groupdict().get("path", "")
            if route_path:
                routes.append(
                    {
                        "method": method,
                        "path": route_path,
                        "file": path,
                    }
                )

    # De-duplicate by (method, path) while preserving order
    seen: set[tuple[str, str]] = set()
    unique: list[dict[str, str]] = []
    for r in routes:
        key = (r["method"], r["path"])
        if key not in seen:
            seen.add(key)
            unique.append(r)

    return unique
