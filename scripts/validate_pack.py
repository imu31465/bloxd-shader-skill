#!/usr/bin/env python3
"""Validate Bloxd shader-pack manifest and distribution constraints.

This checks packaging/layout only. It does NOT parse WGSL, compile API variants,
run the browser WebGPU compiler, or assess visual quality.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from typing import Iterable

MAX_WGSL_FILES = 256
MAX_WGSL_BYTES = 256 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
MAX_ZIP_BYTES = 32 * 1024 * 1024
MAX_ZIP_ENTRIES = 1024
SUPPORTED_COMPRESSION = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}


class ValidationError(Exception):
    """A user-facing pack validation failure."""


def validate_manifest(raw: bytes) -> None:
    if len(raw) > MAX_MANIFEST_BYTES:
        raise ValidationError(f"pack.json exceeds {MAX_MANIFEST_BYTES} bytes")
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"pack.json is not valid UTF-8 JSON: {exc}") from exc

    if not isinstance(manifest, dict):
        raise ValidationError("pack.json must contain a JSON object")
    if type(manifest.get("apiVersion")) is not int or manifest["apiVersion"] != 5:
        raise ValidationError("pack.json apiVersion must be the JSON number 5")
    if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
        raise ValidationError("pack.json name must be a non-empty string")
    if "author" in manifest and not isinstance(manifest["author"], str):
        raise ValidationError("pack.json author must be a string when supplied")
    if "description" in manifest:
        if not isinstance(manifest["description"], str) or not manifest["description"].strip():
            raise ValidationError("pack.json description must be a non-empty string when supplied")
    if "keepCircleShadows" in manifest and not isinstance(manifest["keepCircleShadows"], bool):
        raise ValidationError("pack.json keepCircleShadows must be a boolean when supplied")


def check_wgsl(files: Iterable[tuple[str, bytes]]) -> tuple[int, int]:
    count = 0
    total = 0
    for name, raw in files:
        count += 1
        total += len(raw)
        if total > MAX_WGSL_BYTES:
            raise ValidationError(
                f"WGSL source exceeds the {MAX_WGSL_BYTES}-byte total limit at {name}"
            )
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValidationError(f"{name} is not valid UTF-8: {exc}") from exc
    if count > MAX_WGSL_FILES:
        raise ValidationError(f"pack has {count} WGSL files; maximum is {MAX_WGSL_FILES}")
    return count, total


def validate_directory(root: Path) -> tuple[int, int]:
    root = root.resolve()
    manifest_path = root / "pack.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValidationError("pack.json must be a regular file at the pack root")
    validate_manifest(manifest_path.read_bytes())

    wgsl: list[tuple[str, bytes]] = []
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValidationError(
                f"symbolic links are not supported in packs: {path.relative_to(root)}"
            )
        if not path.is_file() or path.suffix != ".wgsl":
            continue
        resolved = path.resolve()
        if root not in resolved.parents:
            raise ValidationError(f"WGSL path escapes pack root: {path}")
        if len(wgsl) >= MAX_WGSL_FILES:
            raise ValidationError(f"pack has more than {MAX_WGSL_FILES} WGSL files")
        wgsl.append((path.relative_to(root).as_posix(), path.read_bytes()))
    return check_wgsl(wgsl)


def has_zip64_extra(extra: bytes) -> bool:
    """Parse ZIP extra fields and detect header ID 0x0001 (Zip64)."""
    offset = 0
    while offset + 4 <= len(extra):
        header_id = int.from_bytes(extra[offset:offset + 2], "little")
        data_size = int.from_bytes(extra[offset + 2:offset + 4], "little")
        if header_id == 0x0001:
            return True
        offset += 4 + data_size
    return False


def validate_zip(path: Path) -> tuple[int, int]:
    if path.stat().st_size > MAX_ZIP_BYTES:
        raise ValidationError(f"ZIP exceeds {MAX_ZIP_BYTES} bytes")
    try:
        archive = zipfile.ZipFile(path, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValidationError(f"not a readable ZIP archive: {exc}") from exc

    with archive:
        infos = archive.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise ValidationError(
                f"ZIP has {len(infos)} entries; maximum is {MAX_ZIP_ENTRIES}"
            )

        seen: set[str] = set()
        manifest_info: zipfile.ZipInfo | None = None
        wgsl_infos: list[zipfile.ZipInfo] = []
        total_wgsl_size = 0

        for info in infos:
            name = info.filename
            if not name or name.startswith(("/", "\\")) or "\\" in name:
                raise ValidationError(f"unsafe ZIP path: {name!r}")
            pure = PurePosixPath(name)
            if not pure.parts or pure.is_absolute() or any(part in ("..", ".") for part in pure.parts):
                raise ValidationError(f"unsafe ZIP path: {name!r}")
            if ":" in pure.parts[0]:
                raise ValidationError(f"drive-qualified ZIP path is not allowed: {name!r}")
            normalized = pure.as_posix().rstrip("/")
            if normalized in seen:
                raise ValidationError(f"duplicate ZIP path: {name!r}")
            seen.add(normalized)

            if info.flag_bits & 0x1:
                raise ValidationError(f"encrypted ZIP entry is not supported: {name}")
            if info.compress_type not in SUPPORTED_COMPRESSION:
                raise ValidationError(f"unsupported ZIP compression method for {name}")
            if info.extract_version >= 45 or has_zip64_extra(info.extra):
                raise ValidationError(f"Zip64 entry is not supported: {name}")

            if info.is_dir():
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ValidationError(f"symbolic link entry is not supported: {name}")

            if name == "pack.json":
                manifest_info = info
            if pure.suffix == ".wgsl":
                if len(wgsl_infos) >= MAX_WGSL_FILES:
                    raise ValidationError(f"pack has more than {MAX_WGSL_FILES} WGSL files")
                total_wgsl_size += info.file_size
                if total_wgsl_size > MAX_WGSL_BYTES:
                    raise ValidationError(
                        f"WGSL source exceeds the {MAX_WGSL_BYTES}-byte total limit"
                    )
                wgsl_infos.append(info)

        if manifest_info is None:
            raise ValidationError(
                "pack.json must be at the ZIP root (not inside a wrapper folder)"
            )
        if manifest_info.file_size > MAX_MANIFEST_BYTES:
            raise ValidationError(f"pack.json exceeds {MAX_MANIFEST_BYTES} bytes")
        try:
            validate_manifest(archive.read(manifest_info))
        except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
            raise ValidationError(f"could not read pack.json: {exc}") from exc

        wgsl: list[tuple[str, bytes]] = []
        for info in wgsl_infos:
            try:
                wgsl.append((info.filename, archive.read(info)))
            except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                raise ValidationError(f"could not read {info.filename}: {exc}") from exc
        return check_wgsl(wgsl)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check Bloxd API v5 pack layout, manifest, UTF-8, and documented size limits."
    )
    parser.add_argument("pack", type=Path, help="Pack folder or ZIP archive")
    args = parser.parse_args()

    try:
        if args.pack.is_dir():
            count, total = validate_directory(args.pack)
            target = f"folder {args.pack}"
        elif args.pack.is_file() and args.pack.suffix.lower() == ".zip":
            count, total = validate_zip(args.pack)
            target = f"ZIP {args.pack}"
        else:
            raise ValidationError("input must be an existing pack folder or .zip file")
    except (OSError, ValidationError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print(f"PASS: {target}")
    print(f"WGSL files: {count}/{MAX_WGSL_FILES}; source bytes: {total}/{MAX_WGSL_BYTES}")
    print("Checked: root manifest, API version, manifest fields, UTF-8, paths, ZIP features, and size limits.")
    print("Not checked: WGSL syntax/types, eight game variants, WebGPU compilation, game loading, or visual quality.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
