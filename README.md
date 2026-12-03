# Bloxd Shader Pack Skill

An Agent Skills-compatible skill for creating, editing, debugging, optimizing, validating, and packaging **Bloxd.io WebGPU shader packs** in WGSL.

It is designed to make an AI coding assistant use the actual Bloxd shader-pack API and its constraints instead of producing generic GLSL or inventing unsupported rendering features.

## What it covers

- Terrain, water (Liquid), models, and Earth-sky hooks
- WGSL pack structure and the `pack.json` manifest
- API v5 hooks, structures, lighting, shadows, textures, and noise
- Strict / allow variants and conditional fields
- Cloud-texture generation and sky coverage
- Visual design, performance, troubleshooting, testing, and ZIP packaging

## Important capability boundary

The skill explicitly distinguishes the Earth-sky colour and cloud APIs from celestial geometry. The documented shader-pack API can modify Earth-sky colour and cloud coverage, but it cannot reshape the actual sun disc, moon, stars, or replace the skybox. For example, a diamond-shaped sun disc is not directly implementable through the documented shader hooks.

## Install

A skill is a directory with `SKILL.md` at its root. Keep the supporting `references/`, `scripts/`, and `examples/` directories beside it. The containing directory should be named `bloxd-shaderpack`, matching the skill's frontmatter name.

For a manual install, clone directly into that directory:

```bash
git clone https://github.com/imu31465/bloxd-shader-skill.git bloxd-shaderpack
```

Alternatively, download the ZIP release and extract it into a directory named `bloxd-shaderpack`. Clients that support importing `.skill` archives can use the `.skill` release asset directly. A `.skill` file is a ZIP archive with the `.skill` extension; if a client does not recognize that extension, rename it to `.zip` and extract it. The archive contains `SKILL.md` at its root, not inside an extra wrapper folder.

The complete Japanese source documentation is bundled locally at `references/upstream/ja/00-full.md`, so ordinary shader work does not need network access to the documentation site.

## Use

Ask the assistant to create or modify a Bloxd shader pack and describe the desired look or behavior. The skill instructs it to inspect existing pack files, consult the current API documentation, implement a complete pack, and distinguish static review from real in-game testing.

## Included files

- `SKILL.md` — main skill instructions and non-negotiable API rules
- `references/upstream/ja/00-full.md` — bundled full Japanese documentation snapshot for offline reference
- `references/api-v5.md` — hook, variant, manifest, and API quick reference
- `references/sky-clouds-sun.md` — Earth sky, cloud texture, and celestial limitations
- `references/validation-and-packaging.md` — implementation, testing, and packaging workflow
- `references/upstream-sync.md` — pinned source revision and known site/index discrepancies
- `scripts/sync_upstream_docs.py` — refreshes the bundled documentation from upstream
- `scripts/validate_skill.py` and `scripts/package_skill.py` — validate and build both distributions
- `examples/minimal/` — minimal API v5 starter pack

## Releases

Each GitHub Release publishes:

- `bloxd-shaderpack-vX.Y.Z.zip` — portable ZIP package
- `bloxd-shaderpack-vX.Y.Z.skill` — the same ZIP contents using the `.skill` extension
- `SHA256SUMS` — checksums for both archives

Both archives contain the skill files with `SKILL.md` at the archive root. The two files are intentionally byte-identical; only the extension differs. The `.skill` extension is a convenient import convention, while the underlying portable skill remains the Agent Skills directory structure.

### Publish a new version

1. Update `metadata.version` in `SKILL.md` and add the changes to `CHANGELOG.md`.
2. Commit and push the versioned content to `main`.
3. Push the version update to `main`. The **Release skill packages** workflow automatically checks whether that version has already been published and creates a new GitHub Release when needed.
4. To publish manually, open GitHub Actions → **Release skill packages** → **Run workflow** and enter the matching version (for example, `1.0.0`).
5. The workflow validates the skill, builds both archives, and publishes a GitHub Release. The release version must match `metadata.version`. Existing versions are not silently replaced.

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