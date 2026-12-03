"""Unit tests for the Bloxd API v5 pack layout validator."""

from __future__ import annotations

import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate_pack  # noqa: E402


MANIFEST = b'{"apiVersion":5,"name":"Test Pack"}'
WGSL = b"fn bloxdTerrainSurface(s: BloxdSurfaceIn) -> BloxdSurface { return bloxdDefaultSurface(s); }\n"


class ValidateManifestTests(unittest.TestCase):
    def test_accepts_numeric_api_version(self) -> None:
        validate_pack.validate_manifest(MANIFEST)

    def test_rejects_string_api_version(self) -> None:
        with self.assertRaises(validate_pack.ValidationError):
            validate_pack.validate_manifest(b'{"apiVersion":"5","name":"Test"}')

    def test_rejects_boolean_api_version(self) -> None:
        with self.assertRaises(validate_pack.ValidationError):
            validate_pack.validate_manifest(b'{"apiVersion":true,"name":"Test"}')

    def test_rejects_empty_description(self) -> None:
        with self.assertRaises(validate_pack.ValidationError):
            validate_pack.validate_manifest(b'{"apiVersion":5,"name":"Test","description":"  "}')


class PackDirectoryTests(unittest.TestCase):
    def test_valid_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "pack.json").write_bytes(MANIFEST)
            (root / "main.wgsl").write_bytes(WGSL)
            self.assertEqual(validate_pack.validate_directory(root), (1, len(WGSL)))

    def test_accepts_case_insensitive_root_manifest_name(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "PACK.JSON").write_bytes(MANIFEST)
            (root / "main.wgsl").write_bytes(WGSL)
            self.assertEqual(validate_pack.validate_directory(root), (1, len(WGSL)))

    def test_rejects_missing_wgsl_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "pack.json").write_bytes(MANIFEST)
            with self.assertRaisesRegex(validate_pack.ValidationError, "at least one"):
                validate_pack.validate_directory(root)

    def test_rejects_non_utf8_additional_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "pack.json").write_bytes(MANIFEST)
            (root / "main.wgsl").write_bytes(WGSL)
            (root / "notes.txt").write_bytes(b"invalid: " + bytes([0xFF]))
            with self.assertRaisesRegex(validate_pack.ValidationError, "notes.txt.*UTF-8"):
                validate_pack.validate_directory(root)


class PackArchiveTests(unittest.TestCase):
    def test_valid_zip_with_root_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "pack.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("pack.json", MANIFEST)
                archive.writestr("main.wgsl", WGSL)
            self.assertEqual(validate_pack.validate_zip(path), (1, len(WGSL)))

    def test_accepts_case_insensitive_root_manifest_name(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "uppercase.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("PACK.JSON", MANIFEST)
                archive.writestr("main.wgsl", WGSL)
            self.assertEqual(validate_pack.validate_zip(path), (1, len(WGSL)))

    def test_rejects_missing_wgsl_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "empty.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("pack.json", MANIFEST)
            with self.assertRaisesRegex(validate_pack.ValidationError, "at least one"):
                validate_pack.validate_zip(path)

    def test_rejects_manifest_inside_wrapper_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "wrapped.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("my-pack/pack.json", MANIFEST)
                archive.writestr("my-pack/main.wgsl", WGSL)
            with self.assertRaises(validate_pack.ValidationError):
                validate_pack.validate_zip(path)

    def test_rejects_duplicate_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "duplicate.zip"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("pack.json", MANIFEST)
                    archive.writestr("main.wgsl", WGSL)
                    archive.writestr("main.wgsl", WGSL)
            with self.assertRaises(validate_pack.ValidationError):
                validate_pack.validate_zip(path)

    def test_rejects_duplicate_manifest_names_case_insensitively(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "duplicate-manifest.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("pack.json", MANIFEST)
                archive.writestr("PACK.JSON", MANIFEST)
                archive.writestr("main.wgsl", WGSL)
            with self.assertRaisesRegex(validate_pack.ValidationError, "only one root pack.json"):
                validate_pack.validate_zip(path)

    def test_rejects_traversal_and_dot_paths(self) -> None:
        for entry_name in ("../main.wgsl", "folder/./notes.txt"):
            with self.subTest(entry_name=entry_name):
                with tempfile.TemporaryDirectory() as temporary:
                    path = Path(temporary) / "unsafe.zip"
                    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                        archive.writestr("pack.json", MANIFEST)
                        archive.writestr("main.wgsl", WGSL)
                        archive.writestr(entry_name, b"content")
                    with self.assertRaises(validate_pack.ValidationError):
                        validate_pack.validate_zip(path)

    def test_rejects_non_utf8_additional_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "invalid-text.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("pack.json", MANIFEST)
                archive.writestr("main.wgsl", WGSL)
                archive.writestr("notes.txt", b"invalid: " + bytes([0xFF]))
            with self.assertRaisesRegex(validate_pack.ValidationError, "notes.txt.*UTF-8"):
                validate_pack.validate_zip(path)

    def test_rejects_encryption_flag_variants(self) -> None:
        for flag in (0x0001, 0x0040, 0x2000):
            with self.subTest(flag=flag):
                info = zipfile.ZipInfo("main.wgsl")
                info.flag_bits = flag
                with self.assertRaises(validate_pack.ValidationError):
                    validate_pack.validate_zip_entry(info)

    def test_rejects_zip64_extra_field(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "zip64.zip"
            entry = zipfile.ZipInfo("pack.json")
            entry.extract_version = 45
            entry.extra = bytes.fromhex("01000000")
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(entry, MANIFEST)
            with self.assertRaises(validate_pack.ValidationError):
                validate_pack.validate_zip(path)


if __name__ == "__main__":
    unittest.main()
