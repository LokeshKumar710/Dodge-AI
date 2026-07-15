"""
Async VCS client – supports GitHub REST API and Azure DevOps Git REST API.

Returns a list of dicts:
    [{"path": "src/main.py", "content": "...", "language": "python"}, ...]
"""

from __future__ import annotations

import base64
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
from config import get_settings

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".java", ".cs", ".go", ".rb", ".php",
    ".cpp", ".c", ".h", ".rs", ".kt",
    ".swift", ".scala", ".r", ".sh",
}

LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "javascript",
    ".tsx": "typescript",
    ".java": "java",
    ".cs": "csharp",
    ".go": "go",
    ".rb": "ruby",
    ".php": "php",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".rs": "rust",
    ".kt": "kotlin",
    ".swift": "swift",
    ".scala": "scala",
    ".r": "r",
    ".sh": "bash",
}

_SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", "dist", "build",
    ".venv", "venv", "env", "migrations", "vendor",
}


# ── Helpers ────────────────────────────────────────────────────────────────────

def _keep_file(path: str) -> bool:
    """Return True if the file is a supported source file worth analysing."""
    parts = path.replace("\\", "/").split("/")
    for part in parts[:-1]:
        if part in _SKIP_DIRS:
            return False
    return Path(path).suffix.lower() in SUPPORTED_EXTENSIONS


def _parse_github_url(url: str) -> tuple[str, str, str]:
    """
    Parse (owner, repo, ref) from GitHub URLs.
      https://github.com/owner/repo
      https://github.com/owner/repo/tree/branch
    """
    parsed = urlparse(url.rstrip("/"))
    parts = parsed.path.strip("/").split("/")
    if len(parts) < 2:
        raise ValueError(f"Cannot parse GitHub URL: {url}")
    owner, repo = parts[0], parts[1]
    ref = parts[4] if len(parts) >= 5 and parts[2] == "tree" else "HEAD"
    return owner, repo, ref


def _parse_ado_url(url: str) -> tuple[str, str | None, str, str]:
    """
    Parse (org, project_or_None, repo_name, branch) from Azure DevOps URLs.

    Handles both URL forms:
      Standard:  https://dev.azure.com/{org}/{project}/_git/{repo}  → project known
      Short:     https://dev.azure.com/{org}/_git/{repo}            → project=None
    """
    parsed = urlparse(url)
    parts = parsed.path.strip("/").split("/")

    # Standard 4-segment form:  org / project / _git / repo
    if len(parts) >= 4 and parts[2] == "_git":
        org, project, repo_name = parts[0], parts[1], parts[3]

    # Short 3-segment form:  org / _git / repo
    elif len(parts) >= 3 and parts[1] == "_git":
        org = parts[0]
        project = None          # will be resolved via ADO API
        repo_name = parts[2]

    else:
        raise ValueError(
            f"Cannot parse Azure DevOps URL: {url!r}. "
            "Expected https://dev.azure.com/{{org}}/{{project}}/_git/{{repo}} "
            "or https://dev.azure.com/{{org}}/_git/{{repo}}"
        )

    branch = "main"
    m = re.search(r"version=GB([^&]+)", parsed.query)
    if m:
        branch = m.group(1)
    return org, project, repo_name, branch


async def _resolve_ado_project(
    client: httpx.AsyncClient,
    org: str,
    repo_name: str,
    headers: dict,
) -> tuple[str, str]:
    """
    Discover the ADO project and default branch for a repository by querying
    the organisation-level repositories list (no project segment needed).

    Returns:
        (project_name, default_branch)  e.g. ("Bot_API", "master")
    """
    resp = await client.get(
        f"https://dev.azure.com/{org}/_apis/git/repositories",
        headers=headers,
        params={"api-version": "7.1"},
    )
    resp.raise_for_status()
    repos = resp.json().get("value", [])
    for repo in repos:
        if repo.get("name", "").lower() == repo_name.lower():
            project = repo["project"]["name"]
            # defaultBranch is like "refs/heads/main" — strip the prefix
            raw_branch = repo.get("defaultBranch", "refs/heads/main")
            default_branch = raw_branch.replace("refs/heads/", "")
            print(
                f"ADO: resolved project='{project}' default_branch='{default_branch}' for repo '{repo_name}'"
            )
            return project, default_branch
    raise ValueError(
        f"Repository '{repo_name}' not found in Azure DevOps organisation '{org}'. "
        "Check the repo name and PAT token permissions."
    )


# ── GitHub fetcher ─────────────────────────────────────────────────────────────

async def _fetch_github(url: str, token: str) -> list[dict[str, str]]:
    settings = get_settings()
    owner, repo, ref = _parse_github_url(url)
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=settings.request_timeout, follow_redirects=True) as client:
        tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{ref}?recursive=1"
        resp = await client.get(tree_url, headers=headers)
        resp.raise_for_status()
        tree = resp.json().get("tree", [])

        blobs = [
            item for item in tree
            if item["type"] == "blob" and _keep_file(item["path"])
        ][: settings.max_files]

        print(f"GitHub: {len(blobs)} relevant blobs found in {owner}/{repo}")

        files: list[dict[str, str]] = []
        for blob in blobs:
            try:
                blob_resp = await client.get(
                    f"https://api.github.com/repos/{owner}/{repo}/contents/{blob['path']}",
                    headers=headers,
                    params={"ref": ref},
                )
                blob_resp.raise_for_status()
                data = blob_resp.json()

                if data.get("encoding") == "base64":
                    content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
                else:
                    content = data.get("content", "")

                if len(content.encode()) / 1024 > settings.max_file_size_kb:
                    print(f"Skipping large file {blob['path']}")
                    continue

                files.append({
                    "path": blob["path"],
                    "content": content,
                    "language": LANGUAGE_MAP.get(Path(blob["path"]).suffix.lower(), "unknown"),
                })
            except Exception as exc:  # noqa: BLE001
                print(f"Could not fetch {blob['path']}: {exc}")

    return files


# ── Azure DevOps fetcher ───────────────────────────────────────────────────────

async def _fetch_ado(url: str, token: str) -> list[dict[str, str]]:
    settings = get_settings()
    org, project, repo_name, branch = _parse_ado_url(url)
    headers = {
        "Authorization": "Basic " + base64.b64encode(f":{token}".encode()).decode(),
        "Content-Type": "application/json",
    }
    api_version = "7.1-preview.1"

    async with httpx.AsyncClient(timeout=settings.request_timeout, follow_redirects=True) as client:
        # When the URL was the short form (no project), resolve project + default branch
        if project is None:
            project, resolved_branch = await _resolve_ado_project(client, org, repo_name, headers)
            # Only override branch if the URL didn't specify one
            if branch == "main":          # "main" is our parser's default placeholder
                branch = resolved_branch

        base = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo_name}"

        items_url = (
            f"{base}/items"
            f"?scopePath=/&recursionLevel=full"
            f"&versionDescriptor.version={branch}"
            f"&versionDescriptor.versionType=branch"
            f"&api-version={api_version}"
        )
        resp = await client.get(items_url, headers=headers)
        resp.raise_for_status()
        items = resp.json().get("value", [])

        blobs = [
            item for item in items
            if not item.get("isFolder", False) and _keep_file(item["path"])
        ][: settings.max_files]

        print(f"ADO: {len(blobs)} relevant items in {org}/{project}/{repo_name}")

        files: list[dict[str, str]] = []
        for item in blobs:
            try:
                content_resp = await client.get(
                    f"{base}/items",
                    headers=headers,
                    params={
                        "path": item["path"],
                        "versionDescriptor.version": branch,
                        "versionDescriptor.versionType": "branch",
                        "$format": "text",
                        "api-version": api_version,
                    },
                )
                content_resp.raise_for_status()
                content = content_resp.text

                if len(content.encode()) / 1024 > settings.max_file_size_kb:
                    print(f"Skipping large file {item['path']}")
                    continue

                files.append({
                    "path": item["path"].lstrip("/"),
                    "content": content,
                    "language": LANGUAGE_MAP.get(Path(item["path"]).suffix.lower(), "unknown"),
                })
            except Exception as exc:  # noqa: BLE001
                print(f"Could not fetch {item['path']}: {exc}")

    return files



# ── Public entry-point ─────────────────────────────────────────────────────────

async def fetch_files(url: str, token: str) -> list[dict[str, str]]:
    """
    Fetch source files from a GitHub or Azure DevOps repository.
    The provider is detected automatically from the URL:
      - github.com        → GitHub REST API
      - dev.azure.com     → Azure DevOps Git REST API

    Args:
        url:   Full repo URL.
        token: PAT / GitHub personal access token.

    Returns:
        List of {"path", "content", "language"} dicts.
    """
    lowered = url.lower()
    if "github.com" in lowered:
        return await _fetch_github(url, token)
    if "dev.azure.com" in lowered or "visualstudio.com" in lowered:
        return await _fetch_ado(url, token)
    raise ValueError(
        f"Unrecognised repository URL: {url!r}. "
        "Must be a GitHub (github.com) or Azure DevOps (dev.azure.com) URL."
    )
