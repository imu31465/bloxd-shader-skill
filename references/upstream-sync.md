# Upstream Documentation Snapshot

The complete generated Japanese documentation is bundled in this repository at `references/upstream/ja/00-full.md`. It contains all Japanese source documentation pages combined into one searchable Markdown file and makes the shader skill usable without fetching the documentation website at run time.

- Upstream repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Upstream branch: `main`
- Upstream commit checked on 2026-12-04: `7f4971fca954db5bce8c4af107557f28bc94fdf4`
- Upstream tree: `cf900bdc7cebf1297cbff4ddf7f5b1c860597ff3`
- Japanese source pages represented: 85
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

The 2026-12-04 refresh bundles upstream main at 7f4971fca954db5bce8c4af107557f28bc94fdf4 (tree cf900bdc7cebf1297cbff4ddf7f5b1c860597ff3). Since the preceding snapshot, the source added the sky/sun/moon recipes, cloud recipes, expanded celestial render-order details, and related API clarifications; these were also published across the other upstream language editions. The source sync script fetched the Japanese aggregate from the exact recorded commit and updated SOURCE_REVISION.json. The checked revision records documentation provenance, not a claim that the live game runtime or its validator was inspected.

The new recipes are detailed implementation references, but they still require review before copying. The focused skill guide records two concrete issues found in the source examples: the S5 moon-cover helper is passed coordinates that have already been normalized by the half-width, and C2/C5 use a continuous noise scale that differs by a factor of two from the baked texel mapping. The skill also requires zero-safe arithmetic and in-game visual verification.

If the bundled snapshot and live upstream documentation differ, identify the newer source commit, refresh the snapshot, and review the diff. Do not mix API facts from different revisions without explicitly identifying the version. A routine sync updates the generated snapshot and revision metadata; review skill-specific summaries separately, because syncing upstream pages does not automatically make the skill's instructions current.
