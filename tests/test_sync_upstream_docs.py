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
    def test_raw_files_are_fetched_from_the_recorded_commit(self) -> None:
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
                    "fetch",
                    side_effect=[b"# bundled docs\n", b"license text\n"],
                ) as fetch,
                redirect_stdout(output),
            ):
                self.assertEqual(sync_upstream_docs.main(), 0)

            expected_root = (
                "https://raw.githubusercontent.com/imu31465/"
                f"Bloxd.io-How-To-Make-Shader-Packs/{commit_sha}"
            )
            self.assertEqual(
                [item.args[0] for item in fetch.call_args_list],
                [f"{expected_root}/ja/00-full.md", f"{expected_root}/LICENSE"],
            )
            self.assertEqual(fetch_json.call_count, 2)
            revision = json.loads((destination / "SOURCE_REVISION.json").read_text(encoding="utf-8"))
            self.assertEqual(revision["commit"], commit_sha)
            self.assertEqual(revision["tree"], tree_sha)
            self.assertEqual(revision["source_page_count"], 2)
            self.assertEqual((destination / "ja" / "00-full.md").read_bytes(), b"# bundled docs\n")
            self.assertEqual((destination / "LICENSE").read_bytes(), b"license text\n")

    def test_rejects_invalid_commit_sha_before_fetching_raw_files(self) -> None:
        response = {"sha": "main", "commit": {"tree": {"sha": "b" * 40}}}
        with (
            patch.object(sync_upstream_docs, "fetch_json", return_value=response),
            patch.object(sync_upstream_docs, "fetch") as fetch,
            redirect_stdout(StringIO()),
        ):
            self.assertEqual(sync_upstream_docs.main(), 1)
            fetch.assert_not_called()

    def test_rejects_truncated_upstream_tree(self) -> None:
        commit_sha = "a" * 40
        commit_response = {"sha": commit_sha, "commit": {"tree": {"sha": "b" * 40}}}
        tree_response = {"truncated": True, "tree": []}
        with (
            patch.object(sync_upstream_docs, "fetch_json", side_effect=[commit_response, tree_response]),
            patch.object(sync_upstream_docs, "fetch") as fetch,
            redirect_stdout(StringIO()),
        ):
            self.assertEqual(sync_upstream_docs.main(), 1)
            fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
