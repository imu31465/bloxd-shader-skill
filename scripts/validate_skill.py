#!/usr/bin/env python3
"""Structural checks for the Bloxd shaderpack Agent Skill."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_FILE = ROOT / "SKILL.md"
REQUIRED_FILES = (
    "README.md",
    "LICENSE",
    "references/api-v5.md",
    "references/sky-clouds-sun.md",
    "references/validation-and-packaging.md",
    "references/agent-workflow.md",
    "references/visual-design.md",
    "scripts/validate_pack.py",
    "references/upstream-sync.md",
    "references/upstream/README.md",
    "references/upstream/LICENSE",
    "references/upstream/SOURCE_REVISION.json",
    "references/upstream/ja/00-full.md",
    "scripts/sync_upstream_docs.py",
    "scripts/package_skill.py",
    "examples/minimal/pack.json",
    "examples/minimal/pack.wgsl",
)


def validate_upstream_snapshot(root: Path = ROOT) -> list[str]:
    """Validate snapshot metadata without trusting paths supplied by its JSON file."""
    errors: list[str] = []
    upstream_root = root / "references" / "upstream"
    revision_path = upstream_root / "SOURCE_REVISION.json"
    if revision_path.is_symlink() or not revision_path.is_file():
        return ["upstream snapshot revision metadata is missing or not a regular file"]

    try:
        revision = json.loads(revision_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"upstream revision metadata could not be read: {exc}"]

    if not isinstance(revision, dict):
        return ["upstream revision metadata must contain a JSON object"]

    expected_repository = "imu31465/Bloxd.io-How-To-Make-Shader-Packs"
    if revision.get("upstream_repository") != expected_repository:
        errors.append("upstream snapshot repository metadata is invalid")
    if revision.get("branch") != "main":
        errors.append("upstream snapshot branch metadata must be main")
    for key in ("commit", "tree"):
        value = revision.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
            errors.append(f"upstream snapshot {key} must be a full lowercase Git SHA")

    if revision.get("bundled_document") != "ja/00-full.md":
        errors.append("upstream snapshot bundled_document must be ja/00-full.md")

    page_count = revision.get("source_page_count")
    if type(page_count) is not int or page_count < 1:
        errors.append("upstream snapshot source_page_count must be a positive integer")

    document = upstream_root / "ja" / "00-full.md"
    if document.is_symlink() or not document.is_file():
        errors.append("bundled upstream document is missing or not a regular file")
    elif document.stat().st_size == 0:
        errors.append("bundled upstream document is empty")

    license_path = upstream_root / "LICENSE"
    if license_path.is_symlink() or not license_path.is_file():
        errors.append("bundled upstream license is missing or not a regular file")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-version")
    args = parser.parse_args()
    errors: list[str] = []

    if SKILL_FILE.is_symlink() or not SKILL_FILE.is_file():
        errors.append("SKILL.md is missing or not a regular file")
        skill = ""
    else:
        skill = SKILL_FILE.read_text(encoding="utf-8")

    frontmatter = ""
    if not skill.startswith("---\n"):
        errors.append("SKILL.md must start with YAML frontmatter")
    else:
        end = skill.find("\n---\n", 4)
        if end < 0:
            errors.append("YAML frontmatter closing delimiter is missing")
        else:
            frontmatter = skill[4:end]

    name = re.search(r"^name:\s*([a-z0-9-]+)\s*$", frontmatter, re.M)
    description = re.search(r"^description:\s*(.+?)\s*$", frontmatter, re.M)
    version = re.search(
        r'^\s{2}version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$',
        frontmatter,
        re.M,
    )
    if not name or name.group(1) != "bloxd-shaderpack":
        errors.append("frontmatter name must be 'bloxd-shaderpack'")
    if not description or not description.group(1).strip() or len(description.group(1)) > 1024:
        errors.append("frontmatter description must be 1-1024 characters")
    if not version:
        errors.append("metadata.version must be semantic version x.y.z")
    elif args.expected_version and version.group(1) != args.expected_version.removeprefix("v"):
        errors.append(
            f"metadata.version {version.group(1)} does not match expected {args.expected_version}"
        )

    for rel in REQUIRED_FILES:
        path = ROOT / rel
        if path.is_symlink() or not path.is_file():
            errors.append(f"required file is missing or not a regular file: {rel}")

    # Local Markdown links in SKILL.md must stay inside the skill directory.
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", skill):
        if "://" in target or target.startswith("#") or target.startswith("mailto:"):
            continue
        local = target.split("#", 1)[0].split("?", 1)[0]
        if not local:
            continue
        resolved = (ROOT / local).resolve()
        if ROOT.resolve() not in resolved.parents and resolved != ROOT.resolve():
            errors.append(f"SKILL.md link escapes skill directory: {target}")
        elif not resolved.exists():
            errors.append(f"SKILL.md link target does not exist: {target}")

    manifest_path = ROOT / "examples" / "minimal" / "pack.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if not isinstance(manifest, dict):
                errors.append("starter pack.json must contain an object")
            else:
                if type(manifest.get("apiVersion")) is not int or manifest["apiVersion"] != 5:
                    errors.append("starter pack apiVersion must be JSON number 5")
                if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
                    errors.append("starter pack name must be non-empty")
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"starter pack.json could not be read: {exc}")

    errors.extend(validate_upstream_snapshot(ROOT))

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("OK: metadata, local links, required files, starter manifest, and bundled docs")
    print("NOTE: this structural check does not compile WGSL or run Bloxd in-game.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
