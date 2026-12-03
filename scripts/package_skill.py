#!/usr/bin/env python3
"""Validate and create portable .zip and .skill archives."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "bloxd-shaderpack"
EXCLUDE_PARTS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}
EXCLUDE_FILES = {".DS_Store", "Thumbs.db"}
EXCLUDE_ROOTS = {"dist"}


def metadata_version() -> str:
    content = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(
        r'^\s{2}version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$',
        content,
        re.M,
    )
    if not match:
        raise ValueError("SKILL.md metadata.version must be semantic version x.y.z")
    return match.group(1)


def collect_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDE_PARTS for part in rel.parts):
            continue
        if rel.parts[0] in EXCLUDE_ROOTS or path.name in EXCLUDE_FILES:
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(ROOT).as_posix())


def add_file(archive: zipfile.ZipFile, path: Path) -> None:
    name = path.relative_to(ROOT).as_posix()
    info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o100644 & 0xFFFF) << 16
    archive.writestr(info, path.read_bytes())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--version", help="Tag version to compare with skill metadata")
    args = parser.parse_args()

    try:
        version = metadata_version()
        if args.version and args.version.removeprefix("v") != version:
            raise ValueError(
                f"tag version {args.version!r} does not match metadata.version {version!r}"
            )

        validation = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "validate_skill.py"),
                "--expected-version",
                version,
            ],
            cwd=ROOT,
            check=False,
        )
        if validation.returncode:
            return validation.returncode

        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        zip_path = output / f"{SKILL_NAME}-v{version}.zip"
        skill_path = output / f"{SKILL_NAME}-v{version}.skill"
        temporary = output / f".{SKILL_NAME}-v{version}.tmp"
        files = collect_files()
        if not any(path.relative_to(ROOT).as_posix() == "SKILL.md" for path in files):
            raise ValueError("SKILL.md is missing from the package input")

        with zipfile.ZipFile(temporary, "w") as archive:
            for path in files:
                add_file(archive, path)

        with zipfile.ZipFile(temporary, "r") as archive:
            bad_file = archive.testzip()
            if bad_file:
                raise ValueError(f"ZIP integrity check failed at {bad_file}")
            names = archive.namelist()
            if "SKILL.md" not in names:
                raise ValueError("SKILL.md must be at the archive root")
            if any(name.startswith("/") or ".." in Path(name).parts for name in names):
                raise ValueError("Archive contains an unsafe path")

        shutil.copyfile(temporary, zip_path)
        shutil.copyfile(temporary, skill_path)
        temporary.unlink()

        checksums = []
        for path in (zip_path, skill_path):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            checksums.append(f"{digest}  {path.name}")
        (output / "SHA256SUMS").write_text(
            "\n".join(checksums) + "\n", encoding="utf-8"
        )

        print(f"Created: {zip_path}")
        print(f"Created: {skill_path}")
        print(f"Included files: {len(files)}")
        print("Both archives contain SKILL.md at the root and have identical contents.")
        return 0
    except (OSError, UnicodeError, ValueError, zipfile.BadZipFile) as exc:
        print(f"Packaging failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
