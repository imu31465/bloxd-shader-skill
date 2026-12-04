#!/usr/bin/env python3
"""Validate and create portable .zip and .skill archives."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "bloxd-shaderpack"
EXCLUDE_PARTS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".venv",
    "venv",
    "node_modules",
}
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


def validate_archive_path(name: str) -> None:
    """Reject paths that are unsafe or ambiguous on POSIX and Windows."""
    backslash = chr(92)
    if not name or name.startswith(("/", backslash)) or backslash in name:
        raise ValueError(f"unsafe archive path: {name!r}")

    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"unsafe archive path: {name!r}")
    if PurePosixPath(name).is_absolute():
        raise ValueError(f"unsafe archive path: {name!r}")

    windows_path = PureWindowsPath(name)
    if windows_path.is_absolute() or windows_path.drive:
        raise ValueError(f"unsafe Windows archive path: {name!r}")

    forbidden = set('<>:"|?*')
    reserved_devices = {"CON", "PRN", "AUX", "NUL"}
    reserved_devices.update(f"COM{i}" for i in range(1, 10))
    reserved_devices.update(f"LPT{i}" for i in range(1, 10))
    for part in parts:
        if any(ord(char) < 32 or char in forbidden for char in part):
            raise ValueError(f"non-portable archive path: {name!r}")
        if part.endswith((" ", ".")):
            raise ValueError(f"non-portable archive path: {name!r}")
        if part.split(".", 1)[0].upper() in reserved_devices:
            raise ValueError(f"reserved Windows device path: {name!r}")


def validate_archive_paths(names: list[str]) -> None:
    """Reject path collisions on case-insensitive and Unicode-normalizing filesystems."""
    seen: dict[str, str] = {}
    for name in names:
        validate_archive_path(name)
        normalized = unicodedata.normalize("NFC", name).casefold()
        previous = seen.get(normalized)
        if previous is not None:
            raise ValueError(
                f"ambiguous archive paths collide: {previous!r} and {name!r}"
            )
        seen[normalized] = name


def collect_files(root: Path = ROOT, output_dir: Path | None = None) -> list[Path]:
    root = root.resolve()
    output = output_dir.resolve() if output_dir is not None else None
    if output == root:
        raise ValueError("package output directory must not be the skill root")

    files: list[Path] = []
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if any(part in EXCLUDE_PARTS for part in rel.parts):
            continue
        if rel.parts[0] in EXCLUDE_ROOTS or path.name in EXCLUDE_FILES:
            continue
        if output is not None and (path == output or output in path.parents):
            continue
        if path.is_symlink():
            raise ValueError(f"symbolic links are not supported in skill packages: {rel}")
        if not path.is_file():
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        files.append(path)

    names = [path.relative_to(root).as_posix() for path in files]
    validate_archive_paths(names)
    return sorted(files, key=lambda item: item.relative_to(root).as_posix())


def add_file(archive: zipfile.ZipFile, path: Path, root: Path = ROOT) -> None:
    name = path.relative_to(root).as_posix()
    info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o100644 & 0xFFFF) << 16
    archive.writestr(info, path.read_bytes())


def write_archive(files: list[Path], destination: Path, root: Path = ROOT) -> None:
    with zipfile.ZipFile(destination, "w") as archive:
        for path in files:
            add_file(archive, path, root)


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
        if output == ROOT:
            raise ValueError("package output directory must not be the skill root")
        output.mkdir(parents=True, exist_ok=True)
        files = collect_files(output_dir=output)
        zip_path = output / f"{SKILL_NAME}-v{version}.zip"
        skill_path = output / f"{SKILL_NAME}-v{version}.skill"
        temporary = output / f".{SKILL_NAME}-v{version}.tmp"
        if not any(path.relative_to(ROOT).as_posix() == "SKILL.md" for path in files):
            raise ValueError("SKILL.md is missing from the package input")

        write_archive(files, temporary)

        with zipfile.ZipFile(temporary, "r") as archive:
            bad_file = archive.testzip()
            if bad_file:
                raise ValueError(f"ZIP integrity check failed at {bad_file}")
            names = archive.namelist()
            if "SKILL.md" not in names:
                raise ValueError("SKILL.md must be at the archive root")
            validate_archive_paths(names)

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
