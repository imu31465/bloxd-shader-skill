#!/usr/bin/env python3
"""Lightweight structural checks for the Bloxd shaderpack skill.

This does not compile WGSL or validate a pack inside Bloxd. It checks the
Agent Skills metadata, required reference files, and the starter manifest.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_FILE = ROOT / "SKILL.md"
REQUIRED_FILES = (
    ROOT / "README.md",
    ROOT / "references" / "api-v5.md",
    ROOT / "references" / "sky-clouds-sun.md",
    ROOT / "references" / "validation-and-packaging.md",
    ROOT / "examples" / "minimal" / "pack.json",
    ROOT / "examples" / "minimal" / "pack.wgsl",
)


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)


def main() -> int:
    errors: list[str] = []

    if not SKILL_FILE.is_file():
        errors.append("SKILL.md is missing")
    else:
        skill = SKILL_FILE.read_text(encoding="utf-8")
        if not skill.startswith("---\n"):
            errors.append("SKILL.md must start with YAML frontmatter")
        else:
            end = skill.find("\n---\n", 4)
            if end < 0:
                errors.append("YAML frontmatter closing delimiter is missing")
            else:
                frontmatter = skill[4:end]
                name_match = re.search(r"^name:\s*([a-z0-9-]+)\s*$", frontmatter, re.M)
                description_match = re.search(
                    r"^description:\s*(.+?)\s*$", frontmatter, re.M
                )
                if not name_match:
                    errors.append("frontmatter name is missing or invalid")
                else:
                    name = name_match.group(1)
                    if len(name) > 64 or name.startswith("-") or name.endswith("-"):
                        errors.append("frontmatter name violates Agent Skills limits")
                if not description_match:
                    errors.append("frontmatter description is missing")
                elif not description_match.group(1).strip() or len(description_match.group(1)) > 1024:
                    errors.append("frontmatter description must be 1-1024 characters")

    for path in REQUIRED_FILES:
        if not path.is_file():
            errors.append(f"required file is missing: {path.relative_to(ROOT)}")

    manifest_path = ROOT / "examples" / "minimal" / "pack.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if not isinstance(manifest, dict):
                errors.append("starter pack.json must contain a JSON object")
            else:
                if type(manifest.get("apiVersion")) is not int or manifest["apiVersion"] != 5:
                    errors.append("starter pack apiVersion must be the JSON number 5")
                if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
                    errors.append("starter pack name must be a non-empty string")
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"starter pack.json could not be read: {exc}")

    if errors:
        for error in errors:
            fail(error)
        return 1

    print("OK: Agent Skills metadata, required files, and starter manifest")
    print("NOTE: WGSL compilation and in-game validation must be performed separately.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
