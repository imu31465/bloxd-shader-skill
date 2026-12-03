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

This repository is itself a skill directory. Use an Agent Skills-compatible client and install or copy the repository so that the skill is available at:

```text
<your-skills-directory>/
└── bloxd-shaderpack/
    ├── SKILL.md
    └── references/
```

The exact skills directory depends on the client. Keep the `references/` directory next to `SKILL.md`; the main skill refers to those files.

For a manual install, clone this repository and copy the whole repository folder into the skills directory supported by your AI coding tool:

```bash
git clone https://github.com/imu31465/bloxd-shader-skill.git
```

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
- `examples/minimal/` — minimal API v5 starter pack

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