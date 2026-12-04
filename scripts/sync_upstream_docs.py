#!/usr/bin/env python3
"""Refresh the bundled Japanese documentation snapshot from upstream."""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

OWNER = "imu31465"
REPOSITORY = "Bloxd.io-How-To-Make-Shader-Packs"
BRANCH = "main"
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "references" / "upstream"
API_ROOT = f"https://api.github.com/repos/{OWNER}/{REPOSITORY}"
USER_AGENT = "bloxd-shaderpack-skill-doc-sync/1.0"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()


def fetch_json(url: str) -> dict[str, Any]:
    return json.loads(fetch(url).decode("utf-8"))


def main() -> int:
    try:
        commit = fetch_json(f"{API_ROOT}/commits/{BRANCH}")
        commit_sha = commit["sha"]
        if not isinstance(commit_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", commit_sha):
            raise RuntimeError("GitHub returned an invalid upstream commit SHA")
        tree_sha = commit["commit"]["tree"]["sha"]
        tree = fetch_json(f"{API_ROOT}/git/trees/{tree_sha}?recursive=1")
        if tree.get("truncated"):
            raise RuntimeError("GitHub returned a truncated upstream tree")

        source_page_count = sum(
            1
            for item in tree.get("tree", [])
            if item.get("type") == "blob"
            and item.get("path", "").startswith("ja/")
            and item.get("path", "").endswith(".md")
            and item.get("path") != "ja/00-full.md"
        )
        if source_page_count == 0:
            raise RuntimeError("No Japanese documentation pages were found")

        # Pin every raw download to the commit whose tree was counted above.
        # Fetching from the mutable branch name could silently mix revisions if
        # upstream main moves between the API and raw-content requests.
        pinned_raw_root = f"https://raw.githubusercontent.com/{OWNER}/{REPOSITORY}/{commit_sha}"
        document = fetch(f"{pinned_raw_root}/ja/00-full.md")
        license_text = fetch(f"{pinned_raw_root}/LICENSE")

        document_path = DEST / "ja" / "00-full.md"
        document_path.parent.mkdir(parents=True, exist_ok=True)
        DEST.mkdir(parents=True, exist_ok=True)
        document_path.write_bytes(document)
        (DEST / "LICENSE").write_bytes(license_text)

        revision = {
            "upstream_repository": f"{OWNER}/{REPOSITORY}",
            "branch": BRANCH,
            "commit": commit_sha,
            "tree": tree_sha,
            "source_page_count": source_page_count,
            "bundled_document": "ja/00-full.md",
        }
        (DEST / "SOURCE_REVISION.json").write_text(
            json.dumps(revision, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Synced the Japanese documentation ({source_page_count} source pages)")
        print(f"Upstream commit: {commit_sha}")
        print("Review references/upstream/ before committing or releasing.")
        return 0
    except (
        KeyError,
        OSError,
        UnicodeError,
        urllib.error.URLError,
        json.JSONDecodeError,
        RuntimeError,
    ) as exc:
        print(f"Documentation sync failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
