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


class PackArchiveTests(unittest.TestCase):
    def test_valid_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "pack.json").write_bytes(MANIFEST)
            (root / "main.wgsl").write_bytes(WGSL)
            self.assertEqual(validate_pack.validate_directory(root), (1, len(WGSL)))

    def test_valid_zip_with_root_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "pack.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("pack.json", MANIFEST)
                archive.writestr("main.wgsl", WGSL)
            self.assertEqual(validate_pack.validate_zip(path), (1, len(WGSL)))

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

    def test_rejects_traversal_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "traversal.zip"
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("pack.json", MANIFEST)
                archive.writestr("../main.wgsl", WGSL)
            with self.assertRaises(validate_pack.ValidationError):
                validate_pack.validate_zip(path)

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
