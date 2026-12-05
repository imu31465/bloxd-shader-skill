"""Tests for reproducible upstream documentation snapshots."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sync_upstream_docs  # noqa: E402


class SyncUpstreamDocsTests(unittest.TestCase):
    def test_complete_snapshot_is_materialized_from_the_recorded_commit(self) -> None:
        commit_sha = "a" * 40
        tree_sha = "b" * 40
        commit_response = {"sha": commit_sha, "commit": {"tree": {"sha": tree_sha}}}
        tree_response = {
            "truncated": False,
            "tree": [
                {"type": "blob", "path": "ja/api/hooks.md"},
                {"type": "blob", "path": "ja/guides/clouds.md"},
                {"type": "blob", "path": "ja/00-full.md"},
                {"type": "blob", "path": "en/api/hooks.md"},
            ],
        }

        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "upstream"
            output = StringIO()
            with (
                patch.object(sync_upstream_docs, "DEST", destination),
                patch.object(
                    sync_upstream_docs,
                    "fetch_json",
                    side_effect=[commit_response, tree_response],
                ) as fetch_json,
                patch.object(
                    sync_upstream_docs,
                    "materialize_snapshot",
                    return_value=(b"# generated docs\n", b"license text\n"),
                ) as materialize,
                redirect_stdout(output),
            ):
                self.assertEqual(sync_upstream_docs.main(), 0)

            materialize.assert_called_once_with(commit_sha)
            self.assertEqual(fetch_json.call_count, 2)
            revision = json.loads((destination / "SOURCE_REVISION.json").read_text(encoding="utf-8"))
            self.assertEqual(revision["commit"], commit_sha)
            self.assertEqual(revision["tree"], tree_sha)
            self.assertEqual(revision["source_page_count"], 2)
            self.assertEqual((destination / "ja" / "00-full.md").read_bytes(), b"# generated docs\n")
            self.assertEqual((destination / "LICENSE").read_bytes(), b"license text\n")
            self.assertIn("Complete upstream audit bundles were applied", output.getvalue())

    def test_extract_source_archive_rejects_path_traversal(self) -> None:
        import io
        import tarfile

        payload = b"unsafe"
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
            info = tarfile.TarInfo("repo/../escape.txt")
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))

        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(RuntimeError):
                sync_upstream_docs.extract_source_archive(buffer.getvalue(), Path(temporary))

    def test_rejects_invalid_commit_sha_before_materializing_snapshot(self) -> None:
        response = {"sha": "main", "commit": {"tree": {"sha": "b" * 40}}}
        with (
            patch.object(sync_upstream_docs, "fetch_json", return_value=response),
            patch.object(sync_upstream_docs, "materialize_snapshot") as materialize,
            redirect_stdout(StringIO()),
        ):
            self.assertEqual(sync_upstream_docs.main(), 1)
            materialize.assert_not_called()

    def test_rejects_truncated_upstream_tree_before_materializing_snapshot(self) -> None:
        commit_sha = "a" * 40
        commit_response = {"sha": commit_sha, "commit": {"tree": {"sha": "b" * 40}}}
        tree_response = {"truncated": True, "tree": []}
        with (
            patch.object(sync_upstream_docs, "fetch_json", side_effect=[commit_response, tree_response]),
            patch.object(sync_upstream_docs, "materialize_snapshot") as materialize,
            redirect_stdout(StringIO()),
        ):
            self.assertEqual(sync_upstream_docs.main(), 1)
            materialize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
