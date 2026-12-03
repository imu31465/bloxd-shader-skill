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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-version")
    args = parser.parse_args()
    errors: list[str] = []

    if not SKILL_FILE.is_file():
        errors.append("SKILL.md is missing")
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
        if not (ROOT / rel).is_file():
            errors.append(f"required file is missing: {rel}")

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

    revision_path = ROOT / "references" / "upstream" / "SOURCE_REVISION.json"
    if revision_path.is_file():
        try:
            revision = json.loads(revision_path.read_text(encoding="utf-8"))
            document = ROOT / "references" / "upstream" / revision.get("bundled_document", "")
            if not document.is_file() or document.stat().st_size == 0:
                errors.append("bundled upstream document is missing or empty")
            if not revision.get("commit") or int(revision.get("source_page_count", 0)) < 1:
                errors.append("upstream snapshot revision metadata is incomplete")
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"upstream revision metadata could not be read: {exc}")

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print("OK: metadata, local links, required files, starter manifest, and bundled docs")
    print("NOTE: this structural check does not compile WGSL or run Bloxd in-game.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
