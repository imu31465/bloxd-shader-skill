# Bloxd Shader Pack Skill

An Agent Skills-compatible skill for creating, editing, debugging, optimizing, validating, and packaging **Bloxd.io WebGPU shader packs** in WGSL.

It is designed to make an AI coding assistant use the actual Bloxd shader-pack API and its constraints instead of producing generic GLSL or inventing unsupported rendering features.

## What it covers

- Terrain, water (Liquid), models, and Earth-sky hooks
- WGSL pack structure and the `pack.json` manifest
- API v5 hooks, structures, lighting, shadows, textures, and noise
- Strict / allow variants and conditional fields
- Custom cloud rendering, celestial hide-and-repaint techniques, and sky coverage
- Water and ice rendering recipes, texel-stable glints, analytic wave gradients, and depth-aware shore foam
- Multi-file loader architecture, path-ordered WGSL concatenation, pack-wide compile-time switches, and Surface-to-Light data handoff
- Shared lighting pipelines, salted independent hash streams, WGSL `select()` and f32 rounding idioms, wrap-safe animation cycles, and colour grading
- Visual design criteria, coordinate spaces, procedural shapes, performance, troubleshooting, in-game iteration, and ZIP packaging

## Important capability boundary

The skill distinguishes direct native-geometry editing from a documented Earth-sky workaround: the native sun, moon, and stars cannot be edited directly, but a Sky hook can hide their pixels with `bloxdSetCloudCover` and paint replacement shapes or a star field into Earth-sky colour. This supports effects such as a diamond-shaped sun as a hide-and-repaint approximation, with shared celestial masking and different fog behaviour. The skill also covers multi-scale cloud fields, signed-distance shading, moving clouds, and aligned ground shadows.

## Install

A skill is a directory with `SKILL.md` at its root. Keep the supporting `references/`, `scripts/`, and `examples/` directories beside it. The containing directory should be named `bloxd-shaderpack`, matching the skill's frontmatter name.

For a manual install, clone directly into that directory:

```bash
git clone https://github.com/imu31465/bloxd-shader-skill.git bloxd-shaderpack
```

Alternatively, download the ZIP release and extract it into a directory named `bloxd-shaderpack`. Clients that support importing `.skill` archives can use the `.skill` release asset directly. A `.skill` file is a ZIP archive with the `.skill` extension; if a client does not recognize that extension, rename it to `.zip` and extract it. The archive contains `SKILL.md` at its root, not inside an extra wrapper folder.

The complete Japanese source documentation is bundled locally at `references/upstream/ja/00-full.md`, so ordinary shader work does not need network access to the documentation site. The bundled revision is recorded in `references/upstream/SOURCE_REVISION.json` and described in [the sync note](references/upstream-sync.md).

## Use

Ask the assistant to create or modify a Bloxd shader pack and describe the desired look or behavior. The skill requires it to inspect existing files, translate the request into observable visual acceptance criteria, map each effect to the correct hook and coordinate space, check the exact API contract, implement a complete pack, validate packaging, and iterate against actual in-game visuals when access is available. It explicitly separates static/package checks from WGSL compilation, game loading, and visual confirmation.

## Included files

- `SKILL.md` — main skill instructions and non-negotiable API rules
- `references/upstream/ja/00-full.md` — bundled full Japanese documentation snapshot for offline reference
- `references/api-v5.md` — hook, variant, manifest, and API quick reference
- `references/sky-clouds-sun.md` — Earth sky, hide-and-repaint celestial effects, continuous and block-built clouds, moving shadows, and known recipe pitfalls
- `references/water-and-ice.md` — layered water, analytic wave normals, depth absorption, shore foam, and stable ice glints
- `references/pack-architecture.md` — all-file loader semantics, path-ordered concatenation, pack-wide feature flags, private data handoff, derivatives, and shared lighting design
- `references/lighting-and-math.md` — lighting order, separate sun/daylight signals, real shadows, block light, salted hashes, analytic value noise, `select()`, f32 rounding, and wrap-safe timing
- `references/visual-design.md` — visual acceptance criteria, procedural field design, clouds, water, materials, and quality review
- `references/agent-workflow.md` — end-to-end AI execution gates from inspection to verified delivery
- `references/validation-and-packaging.md` — implementation, testing, and packaging workflow
- `references/upstream-sync.md` — pinned source revision and known site/index discrepancies
- `scripts/sync_upstream_docs.py` — refreshes the bundled documentation from upstream
- `scripts/validate_skill.py` — validate skill metadata, links, required resources, and source snapshot
- `scripts/validate_pack.py` — check user pack manifest, ZIP layout, UTF-8, and documented size limits (not a WGSL compiler)
- `scripts/package_skill.py` — build both skill distribution formats
- `examples/minimal/` — minimal API v5 starter pack

## Releases

Each GitHub Release publishes:

- `bloxd-shaderpack-vX.Y.Z.zip` — portable ZIP package
- `bloxd-shaderpack-vX.Y.Z.skill` — the same ZIP contents using the `.skill` extension
- `SHA256SUMS` — checksums for both archives

Both archives contain the skill files with `SKILL.md` at the archive root. The two files are intentionally byte-identical; only the extension differs. The `.skill` extension is a convenient import convention, while the underlying portable skill remains the Agent Skills directory structure.

### Publish a new version

1. Update `metadata.version` in `SKILL.md` and add an entry to `CHANGELOG.md`.
2. Run `python scripts/validate_skill.py`, `python -m unittest discover -s tests -v`, and `python scripts/package_skill.py` locally; the release workflow repeats structural, pack, and unit-test checks before publishing.
3. Merge the versioned changes into `main`. The **Release skill packages** workflow reads `metadata.version`, validates the skill, builds both archives and automatically creates the matching GitHub Release if it does not already exist.
4. To publish manually, open GitHub Actions → **Release skill packages** → **Run workflow** and enter the same version (for example, `1.2.5`).
5. Confirm the workflow succeeded and that the Release page contains the `.zip`, `.skill`, and `SHA256SUMS` assets. Updating files without confirming the published Release is not a completed distribution.

Do not reuse an already-published version tag.

## Upstream documentation

The skill bundles the complete generated Japanese documentation snapshot from the following non-official documentation project. The skill's normal operation uses its local copy; the external links are retained for attribution and update checks:

- Repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Documentation site: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/
- Japanese entry point: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/README/
- English entry point: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/en/README/

Check the upstream repository's latest `main` before relying on version-sensitive details. The website and source repository can temporarily differ during publication; when they do, inspect the source pages and flag the mismatch.

## License and attribution

This skill is distributed under **Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)**, in accordance with the upstream documentation's license.

Adapted from: **imu31465/Bloxd.io-How-To-Make-Shader-Packs**  
Source: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs

Adaptation notes: the source material has been condensed into task-oriented agent instructions, reorganized into focused references, and supplemented with a minimal starter pack plus explicit workflow guidance for feasibility checks, strict-mode compatibility, validation, and honest reporting.

When redistributing or adapting this skill, retain attribution and apply CC BY-SA 4.0 to adaptations. See [LICENSE](LICENSE).