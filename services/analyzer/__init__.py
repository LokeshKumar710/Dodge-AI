

from __future__ import annotations

from typing import Any

from services.analyzer.python_analyzer import analyse_python
from services.analyzer.route_extractor import extract_routes


def analyze(files: list[dict[str, str]]) -> dict[str, Any]:
    """
    Analyse a list of source file dicts and return a consolidated symbol dict.

    Returns:
        {
            "files": [<per-file analysis>],
            "routes": [<all HTTP routes>],
            "summary": {
                "total_files": int,
                "languages": {lang: count},
                "total_functions": int,
                "total_classes": int,
            }
        }
    """
    analysed: list[dict[str, Any]] = []
    all_routes: list[dict[str, str]] = []
    lang_counts: dict[str, int] = {}

    for f in files:
        path = f["path"]
        content = f["content"]
        language = f.get("language", "unknown")

        lang_counts[language] = lang_counts.get(language, 0) + 1

        # Per-language static analysis
        if language == "python":
            file_symbols = analyse_python(path, content)
            file_symbols["raw_snippet"] = content  # keep raw source for AI
        else:
            # For non-Python files pass through the raw source for the AI
            file_symbols = {
                "path": path,
                "language": language,
                "raw_snippet": content,
            }

        # Route extraction works across all languages
        routes = extract_routes(path, content, language)
        file_symbols["routes"] = routes
        all_routes.extend(routes)

        analysed.append(file_symbols)
        print(f"Analysed {path}  lang={language}  routes={len(routes)}")

    total_functions = sum(len(f.get("functions", [])) for f in analysed)
    total_classes = sum(len(f.get("classes", [])) for f in analysed)

    return {
        "files": analysed,
        "routes": all_routes,
        "summary": {
            "total_files": len(analysed),
            "languages": lang_counts,
            "total_functions": total_functions,
            "total_classes": total_classes,
        },
    }
