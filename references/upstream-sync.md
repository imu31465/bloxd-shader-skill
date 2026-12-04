# Upstream Documentation Snapshot

The complete generated Japanese documentation is bundled in this repository at `references/upstream/ja/00-full.md`. It contains all Japanese source documentation pages combined into one searchable Markdown file and makes the shader skill usable without fetching the documentation website at run time.

- Upstream repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Upstream branch: `main`
- Upstream commit checked on 2026-12-04: `b8523dc4ba0ff59f2f39413c614d09d732e7d628`
- Upstream tree: `1376caedb46b4b39342ae97e93c54cd1365b2eb5`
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

The v1.1.1 bundle had fallen behind the upstream parity pass: commit `e036a4c28017ddc42a48332d9b0a9e6191bf0fe3` rebuilt the Japanese shadow guide and corrected several Japanese API / policy sections, then regenerated `ja/00-full.md`. The 2026-12-04 refresh now bundles the current `main` aggregate at `b8523dc4ba0ff59f2f39413c614d09d732e7d628` (the latest commit itself only corrected a Russian fog-field identifier). The source sync script fetched the generated file and updated `SOURCE_REVISION.json`; the checked revision records documentation provenance, not a claim that the live game runtime or its validator was inspected.

If the bundled snapshot and live upstream documentation differ, identify the newer source commit, refresh the snapshot, and review the diff. Do not mix API facts from different revisions without explicitly identifying the version. A routine sync updates the generated snapshot and revision metadata; review skill-specific summaries separately, because syncing upstream pages does not automatically make the skill's instructions current.
