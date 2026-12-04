"""Tests for the skill's bundled upstream snapshot metadata checks."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate_skill  # noqa: E402


class UpstreamSnapshotTests(unittest.TestCase):
    def write_snapshot(self, root: Path, document: str = "ja/00-full.md") -> None:
        upstream = root / "references" / "upstream"
        (upstream / "ja").mkdir(parents=True, exist_ok=True)
        (upstream / "ja" / "00-full.md").write_text("# docs\\n", encoding="utf-8")
        (upstream / "LICENSE").write_text("license\\n", encoding="utf-8")
        revision = {
            "upstream_repository": "imu31465/Bloxd.io-How-To-Make-Shader-Packs",
            "branch": "main",
            "commit": "a" * 40,
            "tree": "b" * 40,
            "source_page_count": 83,
            "bundled_document": document,
        }
        (upstream / "SOURCE_REVISION.json").write_text(
            json.dumps(revision), encoding="utf-8"
        )

    def test_accepts_valid_snapshot_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_snapshot(root)
            self.assertEqual(validate_skill.validate_upstream_snapshot(root), [])

    def test_rejects_document_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_snapshot(root, "../../outside.txt")
            errors = validate_skill.validate_upstream_snapshot(root)
            self.assertTrue(any("bundled_document" in error for error in errors))

    def test_rejects_invalid_commit_and_tree_shas(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_snapshot(root)
            revision_path = root / "references" / "upstream" / "SOURCE_REVISION.json"
            revision = json.loads(revision_path.read_text(encoding="utf-8"))
            revision["commit"] = "main"
            revision["tree"] = "123"
            revision_path.write_text(json.dumps(revision), encoding="utf-8")
            errors = validate_skill.validate_upstream_snapshot(root)
            self.assertTrue(any("commit" in error for error in errors))
            self.assertTrue(any("tree" in error for error in errors))

    def test_rejects_symlinked_bundled_document(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_snapshot(root)
            document = root / "references" / "upstream" / "ja" / "00-full.md"
            document.unlink()
            external = root / "external.md"
            external.write_text("# outside\\n", encoding="utf-8")
            document.symlink_to(external)
            errors = validate_skill.validate_upstream_snapshot(root)
            self.assertTrue(any("regular file" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
