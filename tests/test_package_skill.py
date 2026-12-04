"""Regression tests for safe, portable, deterministic skill packaging."""

from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_skill  # noqa: E402


class ArchivePathTests(unittest.TestCase):
    def test_accepts_portable_relative_path(self) -> None:
        package_skill.validate_archive_path("references/api-v5.md")

    def test_rejects_unsafe_or_windows_ambiguous_paths(self) -> None:
        invalid_paths = (
            "../escape.txt",
            "folder/../escape.txt",
            "folder/./notes.txt",
            "/absolute.txt",
            ".." + chr(92) + "escape.txt",
            "C:" + chr(92) + "outside.txt",
            "C:/outside.txt",
            "notes.txt:stream",
            "folder/CON.txt",
            "folder/trailing. ",
        )
        for name in invalid_paths:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    package_skill.validate_archive_path(name)

    def test_rejects_case_insensitive_collisions(self) -> None:
        with self.assertRaisesRegex(ValueError, "collide"):
            package_skill.validate_archive_paths(["README.md", "readme.MD"])

    def test_rejects_unicode_normalization_collisions(self) -> None:
        composed = "caf" + chr(0x00e9) + ".txt"
        decomposed = "cafe" + chr(0x0301) + ".txt"
        with self.assertRaisesRegex(ValueError, "collide"):
            package_skill.validate_archive_paths([composed, decomposed])


class FileCollectionTests(unittest.TestCase):
    def test_rejects_file_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "skill"
            root.mkdir()
            (root / "SKILL.md").write_text("# test\\n", encoding="utf-8")
            target = Path(temporary) / "outside.txt"
            target.write_text("external content\\n", encoding="utf-8")
            (root / "outside-link.txt").symlink_to(target)
            with self.assertRaisesRegex(ValueError, "symbolic links"):
                package_skill.collect_files(root)

    def test_rejects_directory_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "skill"
            root.mkdir()
            (root / "SKILL.md").write_text("# test\\n", encoding="utf-8")
            external = Path(temporary) / "external"
            external.mkdir()
            (external / "secret.txt").write_text("external content\\n", encoding="utf-8")
            (root / "external-link").symlink_to(external, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symbolic links"):
                package_skill.collect_files(root)

    def test_excludes_existing_output_directory_from_package_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "skill"
            output = root / "custom-packages"
            output.mkdir(parents=True)
            (root / "SKILL.md").write_text("# test\\n", encoding="utf-8")
            (output / "old-release.zip").write_bytes(b"stale")
            files = package_skill.collect_files(root, output)
            self.assertEqual([path.name for path in files], ["SKILL.md"])

    def test_rejects_skill_root_as_output_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, "must not be the skill root"):
                package_skill.collect_files(root, root)

    def test_archive_is_byte_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "skill"
            root.mkdir()
            (root / "SKILL.md").write_text("# deterministic\\n", encoding="utf-8")
            (root / "README.md").write_text("same bytes\\n", encoding="utf-8")
            files = package_skill.collect_files(root)
            first = Path(temporary) / "first.zip"
            second = Path(temporary) / "second.zip"
            package_skill.write_archive(files, first, root)
            package_skill.write_archive(files, second, root)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with zipfile.ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), ["README.md", "SKILL.md"])


if __name__ == "__main__":
    unittest.main()
