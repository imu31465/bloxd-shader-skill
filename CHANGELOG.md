# Changelog

## 1.2.5 — Preset Ultra audit and loader/preprocessor corrections

- Refresh the full Japanese offline manual to upstream `main` at `3beb977084716aa3aade2e201d97a65e2d0ce4a7` (tree `1b57ef98943402ae9ac1b5373e42bf2179848440`, 88 source pages), applying both upstream audit bundles before generating the aggregate.
- Correct the loader contract: every `.wgsl` file is concatenated in lexicographic path order; `pack.wgsl` is conventional, not a special entry file.
- Correct pack-defined preprocessor semantics: all `#define` flags are collected across the pack before any conditional is evaluated; document the validator's directive/name restrictions.
- Add the reference pack's six-of-eleven hook coverage and the genuinely minimal manifest requirements.
- Document the complete ordered water alpha stack, additive `TEXEL_GLINT_ALPHA`, and opaque foam maximum.
- Expand WGSL math guidance for `select()`, f32 rounding, integer conversion, salted PCG3D streams, and separate daylight / sun-height signals.
- Add regression checks for loader, preprocessor, water opacity, and math guidance.

## 1.2.4 — Water, ice, architecture, lighting, and block-cloud systems

- Refresh the Japanese upstream snapshot to `0ac066a55e0d8d39692a581b2afa7ba7d4c05bdc` (88 source pages).
- Add task-specific guides for layered water and ice, pack architecture and per-fragment data flow, and the shared lighting/math toolbox.
- Integrate analytic water gradients, stable texel glints, depth absorption, shore foam, AO-preserving ice whitening, and strict/allow variant guidance.
- Add the volumetric-style block-cloud ray-march recipe, DDA ordering checks, and horizon dome mapping to the cloud guide.
- Extend the known continuous-cloud coordinate mismatch warning to the C6 combined sample.
- Add targeted regression tests for new source coverage and integration rules.

## 1.2.3 — Current sky, celestial, and cloud techniques

- Refresh the bundled Japanese documentation to upstream `main` at `7f4971fca954db5bce8c4af107557f28bc94fdf4` (85 source pages).
- Sync the sky/sun/moon and cloud recipes present in all ten upstream locales into the bundled Japanese snapshot and task-oriented skill guidance.
- Correct the capability boundary: native celestial geometry is not directly editable, but Sky + `bloxdSetCloudCover` supports hide-and-repaint substitutes such as diamond suns, custom moons, and star fields.
- Document the 512×512 cloud bake, signed-distance shading, multi-scale periodic cloud fields, wind-driven lookup, and aligned ground-shadow mapping.
- Record and guard against two source-recipe defects: the moon cover helper's double-normalized coordinates and the C2/C5 cloud continuous-field scale mismatch.
- Add regression checks for pinned source metadata, new sky/cloud recipe coverage, and the known mapping pitfalls.

## 1.2.2 — Safe and portable package generation

- Reject symbolic links during package collection so linked files outside the skill cannot be silently copied into release archives.
- Reject traversal, backslash, drive, alternate-stream, reserved-device, case-collision, and Unicode-normalization-collision archive paths.
- Exclude an existing custom output directory from package inputs and prevent using the skill root itself as the output directory.
- Strengthen upstream snapshot metadata validation for repository identity, branch, full commit/tree SHAs, page count, bundled-document path, and regular-file checks.
- Add regression tests for symlink handling, archive path portability, deterministic archives, output-directory exclusion, and snapshot metadata validation.

## 1.2.1 — Reproducible sync and release gates

- Pin upstream raw-document and license downloads to the exact commit recorded in snapshot metadata.
- Add mocked tests for commit-pinned synchronization, invalid source SHAs, and truncated trees.
- Run the full validation/test suite before creating sync PRs and publishing releases, rather than relying only on a parallel CI workflow.

## 1.2.0 — Current upstream and API guidance

- Refresh the bundled Japanese documentation after the upstream cross-language parity and shadow-guide corrections.
- Correct the `BLOXD_ALPHA` variant matrix to include every allow variant, including `allow.sky`.
- Document the eight built-in noise functions, their repeat periods, periodic tiling, and seamless time-loop options.
- Clarify that custom cloud accessors require the `bloxdCloudTexture` bake hook and that frame-wide helpers are unavailable inside the bake.
- Document the engine-owned `bloxdPackInputs` uniform and distinguish local loader ZIP limits from in-game catalogue publishing limits.
- Update upstream provenance and release instructions.

## 1.1.1 — Pack validation completeness

- Require at least one WGSL file and enforce the documented 1–256 file range.
- Validate UTF-8 for every included file, not only `pack.json` and WGSL sources.
- Accept the loader's case-insensitive root manifest naming while rejecting duplicate manifest spellings.
- Reject additional ZIP encryption flag variants and malformed path segments.
- Add regression tests for empty packs, case-insensitive manifests, invalid additional files, path ambiguity, and encryption flags.
- Clarify cloud mask polarity, signed-distance range, integer texel addressing, and the limits of sub-texel animation.


## 1.1.0 — Visual quality and agent execution upgrade

- Expanded the skill into a complete end-to-end workflow with explicit inspection, planning, implementation, validation, visual iteration, and delivery gates.
- Added visual acceptance criteria and guidance for procedural shape design, realistic clouds, lighting, water, models, animation, and screenshot-based review.
- Clarified documentation precedence and warned against copying stale v4-era guide snippets into API v5 shaders.
- Expanded API v5 guidance for WGSL restrictions, overlapping material flags, texture ID/rotation semantics, lighting order, safe vector math, and strict/allow compatibility.
- Added a pack folder/ZIP validator for manifest, archive layout, UTF-8, and documented size limits; explicitly states it is not a WGSL compiler.
- Updated upstream snapshot audit metadata after confirming the bundled Japanese aggregate matches the current upstream Japanese aggregate.


## 1.0.0 — Initial distributable release

- Added the Bloxd.io WebGPU shader-pack Agent Skill for API v5.
- Bundled the full Japanese shader-pack documentation snapshot for offline reference.
- Added upstream documentation synchronization through reviewable weekly PRs.
- Added structural validation and reproducible package generation.
- Added GitHub Release automation for both `.zip` and `.skill` assets, including SHA-256 checksums.
