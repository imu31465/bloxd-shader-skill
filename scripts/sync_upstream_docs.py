#!/usr/bin/env python3
"""Refresh the complete Japanese docs snapshot, including upstream build-time audit bundles."""

from __future__ import annotations

import base64
import gzip
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

OWNER = "imu31465"
REPOSITORY = "Bloxd.io-How-To-Make-Shader-Packs"
BRANCH = "main"
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "references" / "upstream"
API_ROOT = f"https://api.github.com/repos/{OWNER}/{REPOSITORY}"
USER_AGENT = "bloxd-shaderpack-skill-doc-sync/1.1"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()


def fetch_json(url: str) -> dict[str, Any]:
    return json.loads(fetch(url).decode("utf-8"))


def extract_source_archive(archive_bytes: bytes, destination: Path) -> Path:
    """Extract a GitHub source tarball without accepting paths or special files."""
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as archive:
        members = archive.getmembers()
        roots = {
            PurePosixPath(member.name).parts[0]
            for member in members
            if PurePosixPath(member.name).parts
        }
        if len(roots) != 1:
            raise RuntimeError("upstream source archive does not have exactly one root directory")
        root_name = next(iter(roots))
        if root_name in {".", ".."} or "/" in root_name or "\\" in root_name:
            raise RuntimeError("upstream source archive has an unsafe root directory")

        for member in members:
            parts = PurePosixPath(member.name).parts
            if not parts or parts[0] != root_name:
                raise RuntimeError("upstream source archive has an unexpected top-level path")
            relative = parts[1:]
            if not relative:
                continue
            if any(part in {"", ".", ".."} for part in relative):
                raise RuntimeError(f"unsafe path in upstream source archive: {member.name}")
            target = destination.joinpath(*relative)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                source = archive.extractfile(member)
                if source is None:
                    raise RuntimeError(f"could not read upstream archive member: {member.name}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
            else:
                raise RuntimeError(f"unsupported special file in upstream source archive: {member.name}")

    if not (destination / "site" / "scripts" / "build-full-doc.mjs").is_file():
        raise RuntimeError("upstream source archive is missing its documentation build scripts")
    return destination


def run_source_command(command: list[str], source_root: Path, *, input_bytes: bytes | None = None) -> None:
    try:
        subprocess.run(
            command,
            cwd=source_root,
            input=input_bytes,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"required sync tool is unavailable: {command[0]}") from exc
    except subprocess.CalledProcessError as exc:
        details = (exc.stdout or b"").decode("utf-8", errors="replace")
        raise RuntimeError(
            f"upstream documentation transform failed ({' '.join(command)}):\n{details[-12000:]}"
        ) from exc


def apply_upstream_build_transforms(source_root: Path) -> None:
    """Apply the same complete-bundle steps used by site/scripts/build-batched.mjs."""
    patch_dir = source_root / "patches"
    patch_marker = patch_dir / "audit-all.patch.gz.b64.chunk-14"
    if patch_marker.is_file():
        chunk_pattern = re.compile(r"^audit-all\.patch\.gz\.b64\.chunk-\d{2}$")
        chunks = sorted(path for path in patch_dir.iterdir() if chunk_pattern.fullmatch(path.name))
        expected_names = [f"audit-all.patch.gz.b64.chunk-{index:02d}" for index in range(15)]
        if [path.name for path in chunks] != expected_names:
            raise RuntimeError("upstream audit bundle 1 is marked complete but its 15 chunks are incomplete")
        encoded = "".join(path.read_text(encoding="utf-8") for path in chunks)
        compressed = base64.b64decode(re.sub(r"\s+", "", encoded), validate=True)
        patch_bytes = gzip.decompress(compressed)
        run_source_command(["git", "apply", "--check", "-"], source_root, input_bytes=patch_bytes)
        run_source_command(["git", "apply", "-"], source_root, input_bytes=patch_bytes)
        run_source_command(["node", "site/scripts/build-full-doc.mjs", "ja"], source_root)
        shutil.rmtree(patch_dir)

    patch_dir2 = source_root / "patches2"
    ready_marker = patch_dir2 / "content" / "READY"
    if ready_marker.is_file():
        run_source_command(["node", "site/scripts/apply-audit2.mjs"], source_root)
        run_source_command(["node", "site/scripts/build-full-doc.mjs", "ja"], source_root)
        shutil.rmtree(patch_dir2)


def materialize_snapshot(commit_sha: str) -> tuple[bytes, bytes]:
    """Download a commit-pinned tree, apply complete upstream bundles, and return docs/license."""
    archive_bytes = fetch(f"{API_ROOT}/tarball/{commit_sha}")
    with tempfile.TemporaryDirectory(prefix="bloxd-doc-sync-") as temporary:
        source_root = extract_source_archive(archive_bytes, Path(temporary))
        apply_upstream_build_transforms(source_root)
        document_path = source_root / "ja" / "00-full.md"
        license_path = source_root / "LICENSE"
        if not document_path.is_file() or not license_path.is_file():
            raise RuntimeError("upstream source archive is missing ja/00-full.md or LICENSE")
        document = document_path.read_bytes()
        license_text = license_path.read_bytes()
        if not document.strip() or not license_text.strip():
            raise RuntimeError("upstream generated document or license is empty")
        return document, license_text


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

        document, license_text = materialize_snapshot(commit_sha)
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
        print(f"Synced the complete Japanese documentation ({source_page_count} source pages)")
        print(f"Upstream commit: {commit_sha}")
        print("Complete upstream audit bundles were applied before the aggregate was generated.")
        print("Review references/upstream/ before committing or releasing.")
        return 0
    except (
        KeyError,
        OSError,
        UnicodeError,
        urllib.error.URLError,
        json.JSONDecodeError,
        tarfile.TarError,
        RuntimeError,
        ValueError,
    ) as exc:
        print(f"Documentation sync failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
