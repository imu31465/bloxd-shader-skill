# Upstream Documentation Snapshot

The complete generated Japanese documentation is bundled in this repository at `references/upstream/ja/00-full.md`. It contains all Japanese source documentation pages combined into one searchable Markdown file and makes the shader skill usable without fetching the documentation website at run time.

- Upstream repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Upstream branch: `main`
- Upstream commit checked on 2026-12-04: `0ac066a55e0d8d39692a581b2afa7ba7d4c05bdc`
- Upstream tree: `592e04b057c2f13398b56fc8552944fef6a371dc`
- Japanese source pages represented: 88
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

The 2026-12-04 refresh bundles upstream main at 0ac066a55e0d8d39692a581b2afa7ba7d4c05bdc (tree 592e04b057c2f13398b56fc8552944fef6a371dc). Since the previous snapshot, the source added full water and ice recipe systems, a large-pack architecture guide, an integrated lighting pipeline, reusable math recipes, and a block-built cloud ray-marching technique. The Japanese aggregate was regenerated from those source pages and fetched from the exact recorded commit. This pin records documentation provenance, not proof that the live game's current runtime was tested.

The focused skill references now cover those new workflows. Recipe examples still need independent review: the water W12 integration excerpt has a suspicious extra closing brace, and derivative-dependent shore foam must compute bloxdOpaqueBehind() / derivatives before divergent early returns. The C7 block-cloud DDA must update and compare the current next-boundary times after each step. The known C2/C5 continuous-cloud mapping mismatch also appears in C6: the published continuous field uses twice the frequency of the baked texel field unless the scale*32 mapping is applied. These are implementation-review warnings, not claims that every source example is invalid.

Upstream recipe status labels and verification notes remain source-reported. A documentation sync does not compile all eight target variants or confirm in-game appearance; the skill requires those checks separately.

If the bundled snapshot and live upstream documentation differ, identify the newer source commit, refresh the snapshot, and review the diff. Do not mix API facts from different revisions without explicitly identifying the version. A routine sync updates the generated snapshot and revision metadata; review skill-specific summaries separately, because syncing upstream pages does not automatically make the skill's instructions current.
