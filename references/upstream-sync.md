# Upstream Documentation Snapshot

The complete generated Japanese documentation is bundled in this repository at `references/upstream/ja/00-full.md`. It contains all Japanese source documentation pages combined into one searchable Markdown file and makes the shader skill usable without fetching the documentation website at run time.

- Upstream repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Upstream branch: `main`
- Upstream commit checked on 2026-12-04: `24f496a74ef86c724b9b4a81e75b26496bb7e967`
- Upstream tree: `a3d9398167c99c991d8a85c3dcb7531b5917d77a`
- Japanese source pages represented: 83
- Bundled document: `references/upstream/ja/00-full.md`
- Generated source file excluded from the page count: `ja/00-full.md` (the bundle itself is included locally)
- License: CC BY-SA 4.0; full license text is bundled at `references/upstream/LICENSE`

## Update

Run:

```bash
python scripts/sync_upstream_docs.py
```

The script refreshes only `references/upstream/ja/00-full.md`, `references/upstream/LICENSE`, and `references/upstream/SOURCE_REVISION.json`. Review the diff before committing or creating a release. Skill instructions, examples, and summaries are not overwritten.

## Precedence

For shader implementation, use the bundled document first. The summaries under `references/*.md` provide concise workflow guidance; the full API explanations, recipes, compatibility details, and troubleshooting material are in the bundled source snapshot. External links are kept for attribution and update checks, not as the only place where API details exist.

During the 2026-12-04 audit, the bundled Japanese aggregate was compared byte-for-byte with upstream `ja/00-full.md` at the current `main` head and matched exactly. The latest upstream commit at that check updated the Korean localization; it did not change the Japanese aggregate. The `SOURCE_REVISION.json` file records the checked repository commit/tree, not a claim that the live game runtime or its validator was inspected.

If the bundled snapshot and live upstream documentation differ, identify the newer source commit, refresh the snapshot, and review the diff. Do not mix API facts from different revisions without explicitly identifying the version. A routine sync updates the generated snapshot and revision metadata; review skill-specific summaries separately, because syncing upstream pages does not automatically make the skill's instructions current.
