#!/usr/bin/env python3
"""Validate Bloxd shader-pack manifest and distribution constraints.

This checks packaging/layout only. It does NOT parse WGSL, compile API variants,
run the browser WebGPU compiler, or assess visual quality.
"""

from __future__ import annotations

import argparse
import codecs
import json
import sys
import zipfile
import zlib
from pathlib import Path, PurePosixPath
from typing import BinaryIO

MAX_WGSL_FILES = 256
MAX_WGSL_BYTES = 256 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
MAX_ZIP_BYTES = 32 * 1024 * 1024
MAX_ZIP_ENTRIES = 1024
SUPPORTED_COMPRESSION = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
ENCRYPTION_FLAGS = 0x0001 | 0x0040 | 0x2000
UTF8_CHUNK_SIZE = 64 * 1024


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


def validate_utf8_stream(stream: BinaryIO, name: str) -> None:
    """Validate UTF-8 incrementally without loading the entire file into memory."""
    decoder = codecs.getincrementaldecoder("utf-8")()
    try:
        while chunk := stream.read(UTF8_CHUNK_SIZE):
            decoder.decode(chunk)
        decoder.decode(b"", final=True)
    except UnicodeDecodeError as exc:
        raise ValidationError(f"{name} is not valid UTF-8: {exc}") from exc


def validate_utf8_file(path: Path, display_name: str) -> None:
    try:
        with path.open("rb") as stream:
            validate_utf8_stream(stream, display_name)
    except ValidationError:
        raise
    except OSError as exc:
        raise ValidationError(f"could not read {display_name}: {exc}") from exc


def check_wgsl_count_and_size(count: int, total: int) -> tuple[int, int]:
    if count < 1:
        raise ValidationError("pack must contain at least one .wgsl file")
    if count > MAX_WGSL_FILES:
        raise ValidationError(f"pack has {count} WGSL files; maximum is {MAX_WGSL_FILES}")
    if total > MAX_WGSL_BYTES:
        raise ValidationError(
            f"WGSL source totals {total} bytes; maximum is {MAX_WGSL_BYTES}"
        )
    return count, total


def find_root_manifest(root: Path) -> Path:
    try:
        matches = [
            child for child in root.iterdir()
            if child.name.casefold() == "pack.json"
        ]
    except OSError as exc:
        raise ValidationError(f"could not inspect pack root: {exc}") from exc
    if not matches:
        raise ValidationError("pack.json must exist at the pack root")
    if len(matches) > 1:
        raise ValidationError("pack must contain only one root pack.json (case-insensitive)")
    manifest_path = matches[0]
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValidationError("pack.json must be a regular file at the pack root")
    return manifest_path


def validate_directory(root: Path) -> tuple[int, int]:
    root = root.resolve()
    if not root.is_dir():
        raise ValidationError("pack input must be a directory")

    manifest_path = find_root_manifest(root)
    try:
        manifest_size = manifest_path.stat().st_size
        if manifest_size > MAX_MANIFEST_BYTES:
            raise ValidationError(f"pack.json exceeds {MAX_MANIFEST_BYTES} bytes")
        manifest_raw = manifest_path.read_bytes()
    except OSError as exc:
        raise ValidationError(f"could not read {manifest_path.name}: {exc}") from exc
    validate_manifest(manifest_raw)

    wgsl_count = 0
    wgsl_total = 0
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValidationError(
                f"symbolic links are not supported in packs: {path.relative_to(root)}"
            )
        if not path.is_file():
            continue

        relative = path.relative_to(root).as_posix()
        if path.suffix == ".wgsl":
            wgsl_count += 1
            try:
                wgsl_total += path.stat().st_size
            except OSError as exc:
                raise ValidationError(f"could not stat {relative}: {exc}") from exc
            if wgsl_count > MAX_WGSL_FILES:
                raise ValidationError(f"pack has more than {MAX_WGSL_FILES} WGSL files")
            if wgsl_total > MAX_WGSL_BYTES:
                raise ValidationError(
                    f"WGSL source exceeds the {MAX_WGSL_BYTES}-byte total limit at {relative}"
                )
        validate_utf8_file(path, relative)

    return check_wgsl_count_and_size(wgsl_count, wgsl_total)


def has_zip64_extra(extra: bytes) -> bool:
    """Parse ZIP extra fields, rejecting malformed data and Zip64 headers."""
    offset = 0
    while offset < len(extra):
        if offset + 4 > len(extra):
            raise ValidationError("malformed ZIP extra field")
        header_id = int.from_bytes(extra[offset:offset + 2], "little")
        data_size = int.from_bytes(extra[offset + 2:offset + 4], "little")
        offset += 4
        if offset + data_size > len(extra):
            raise ValidationError("malformed ZIP extra field length")
        if header_id == 0x0001:
            return True
        offset += data_size
    return False


def validate_zip_entry(info: zipfile.ZipInfo) -> None:
    name = info.filename
    if not name or name.startswith(("/", "\\")) or "\\" in name:
        raise ValidationError(f"unsafe ZIP path: {name!r}")

    path_without_directory_slash = name[:-1] if info.is_dir() and name.endswith("/") else name
    raw_parts = path_without_directory_slash.split("/")
    if not path_without_directory_slash or any(part in ("", ".", "..") for part in raw_parts):
        raise ValidationError(f"unsafe ZIP path: {name!r}")

    pure = PurePosixPath(path_without_directory_slash)
    if pure.is_absolute() or ":" in raw_parts[0]:
        raise ValidationError(f"unsafe ZIP path: {name!r}")

    if info.flag_bits & ENCRYPTION_FLAGS:
        raise ValidationError(f"encrypted ZIP entry is not supported: {name}")
    if info.compress_type not in SUPPORTED_COMPRESSION:
        raise ValidationError(f"unsupported ZIP compression method for {name}")
    if info.extract_version >= 45 or has_zip64_extra(info.extra):
        raise ValidationError(f"Zip64 entry is not supported: {name}")

    if not info.is_dir():
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ValidationError(f"symbolic link entry is not supported: {name}")


def validate_zip_utf8(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> None:
    try:
        with archive.open(info, "r") as stream:
            validate_utf8_stream(stream, info.filename)
    except ValidationError:
        raise
    except (OSError, EOFError, RuntimeError, zipfile.BadZipFile, NotImplementedError, zlib.error) as exc:
        raise ValidationError(f"could not read {info.filename}: {exc}") from exc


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
        manifest_infos: list[zipfile.ZipInfo] = []
        wgsl_infos: list[zipfile.ZipInfo] = []
        wgsl_total = 0

        for info in infos:
            validate_zip_entry(info)
            name = info.filename
            normalized = name[:-1] if info.is_dir() and name.endswith("/") else name
            if normalized in seen:
                raise ValidationError(f"duplicate ZIP path: {name!r}")
            seen.add(normalized)

            if info.is_dir():
                continue

            if normalized.casefold() == "pack.json":
                manifest_infos.append(info)
            if PurePosixPath(normalized).suffix == ".wgsl":
                wgsl_infos.append(info)
                wgsl_total += info.file_size
                if len(wgsl_infos) > MAX_WGSL_FILES:
                    raise ValidationError(f"pack has more than {MAX_WGSL_FILES} WGSL files")
                if wgsl_total > MAX_WGSL_BYTES:
                    raise ValidationError(
                        f"WGSL source exceeds the {MAX_WGSL_BYTES}-byte total limit"
                    )

        if not manifest_infos:
            raise ValidationError(
                "pack.json must be at the ZIP root (not inside a wrapper folder)"
            )
        if len(manifest_infos) > 1:
            raise ValidationError("ZIP must contain only one root pack.json (case-insensitive)")
        manifest_info = manifest_infos[0]
        if manifest_info.file_size > MAX_MANIFEST_BYTES:
            raise ValidationError(f"pack.json exceeds {MAX_MANIFEST_BYTES} bytes")

        # The loader requires every included file to be valid UTF-8, not only shader sources.
        for info in infos:
            if not info.is_dir():
                validate_zip_utf8(archive, info)

        try:
            manifest_raw = archive.read(manifest_info)
        except (OSError, EOFError, RuntimeError, zipfile.BadZipFile, NotImplementedError, zlib.error) as exc:
            raise ValidationError(f"could not read pack.json: {exc}") from exc
        validate_manifest(manifest_raw)

        return check_wgsl_count_and_size(len(wgsl_infos), wgsl_total)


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
    print("Checked: root manifest, API version, required WGSL file, UTF-8 files, paths, ZIP features, and size limits.")
    print("Not checked: WGSL syntax/types, eight game variants, WebGPU compilation, game loading, or visual quality.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
