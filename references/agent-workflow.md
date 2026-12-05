# End-to-End Shader Agent Workflow

This is the execution checklist for an AI asked to create or modify a Bloxd shader pack. Follow each gate in order. The task is not complete merely because WGSL text was produced.

## Gate 1 — Inspect the starting point

- Read the user's visual request and supplied reference images.
- Inspect every existing `pack.json` and `.wgsl` file, including subdirectories.
- Identify API version, current hooks, helper naming, file concatenation order, and existing behaviour.
- Record what must be preserved. Do not replace working code to avoid understanding it.

## Gate 2 — Turn the request into a testable specification

Write down:

- Target: Terrain, Liquid, Model, Earth Sky, cloud texture, or multiple targets.
- Visible change: material, geometry, lighting, shadow, opacity, animation, colour palette, or pattern.
- Scope: exactly which materials, entities, scenes, or surfaces should be affected.
- Preservation: features and materials that must remain vanilla or unchanged.
- Visual acceptance criteria: at least three concrete properties that can be checked in game.
- Technical constraints: strict compatibility, target API/build, expected platform, and performance sensitivity.
- Known limitations and the closest honest approximation.

A phrase such as "realistic clouds" is not a complete spec. Convert it into observable properties such as large coherent masses, gaps, soft boundaries, layered billows, depth cues, and smooth non-flickering movement.

## Gate 3 — Map every feature to the API

Create a small table before coding:

| Requested feature | Hook / input | Coordinate space | Constraints |
|---|---|---|---|
| Terrain surface palette | Terrain Surface | position or texture UV | preserve tint/AO baseline |
| Specular / rim / lighting | Terrain, Liquid, or Model Light | render position, normal, eye position | zero-safe directions; fog/emission order |
| Water transparency / depth | Liquid Surface / Light | scene depth when enabled | `BLOXD_ALPHA`, `BLOXD_SCENE_DEPTH` |
| Water geometry waves | Liquid Vertex | vertex position | allow-only; guard entire hook and dependencies |
| Player / item / model style | Model Surface / Light | model local position and flags | distinguish placed, held, dropped, thrown, lifeform |
| Water appearance | Liquid Surface / Light | world-space wave field, view/light half-vectors | pseudo-reflection only; no scene colour or SSR; depth/alpha guards |
| Ice material | Terrain Light + `bloxdTextureIdIce` | world-stable texel identity | do not branch on ice texture IDs in Model; preserve AO and fog order |
| Earth sky colour | Sky Light | sky direction | Earth sky only; default helper preserves atmosphere |
| Painted sun/moon/star replacement | Sky Light + `bloxdSetCloudCover` | angular offset from celestial direction | hide native layers, then repaint; shared cover mask; replacement is behind fog |
| Cloud shape and shading | Cloud Texture + Sky Light + cloud accessors | periodic 512×512 field and sky-ray intersection | one-time bake; align continuous noise and integer texel mappings |
| Moving cloud shadows | Terrain / Model Light + shared cloud mapping | world position and light-ray/cloud-plane intersection | same wind offset and world-to-texel transform as Sky; retain ambient floor |

Read exact signatures and call-site restrictions for each row. If a feature needs a capability the API does not expose, remove it from the implementation plan or label the approximation explicitly.

## Gate 4 — Research exact symbols and stale recipes

Search the bundled full documentation for every symbol and field that will be used. Read the current API sections for:

- Hooks and hook reachability
- Input/output structures and conditional fields
- Functions and noise functions
- Preprocessor and all eight variants
- Restrictions and reserved identifiers
- Texture API and texture catalogue, if sampling textures
- Lighting and shadow API, if changing illumination
- Pack format, validation, testing, performance, and constraints
- The specific recipes/guides relevant to the requested effect: for water/ice read `references/water-and-ice.md` and the bundled `水のレシピ` / `氷のレシピ`; for architecture and shared pipeline read `references/pack-architecture.md` and the bundled `パックの設計` section; for lighting/math read `references/lighting-and-math.md` plus the bundled `照明` / `数式小技集`; for sky/cloud read `references/sky-clouds-sun.md` and the bundled `空・太陽・月のレシピ` / `雲のレシピ`.
- Audit recipe coordinate units, cover-mask dimensions, zero-vector paths, `select()` operands, and wrap periods before copying. The current source S5 moon cover and C2/C5 cloud coordinate examples contain issues documented in `references/sky-clouds-sun.md`.

Treat a recipe as an example, not as an API authority. Check its hook signature, API version, field names, macro guards, arithmetic, and fog/emission handling before borrowing it. Do not copy a v4 snippet into a v5 pack.

## Gate 5 — Design the shader before writing it

- Choose the minimum set of hooks that can express the effect.
- State which values are world-space, render-space, model-local, texture-space, or sky-space.
- Choose the stable anchor for every procedural pattern.
- Define spatial scales, animation speed, thresholds, smoothing widths, colour palette, and blend strength.
- Decide where the unmodified engine output is the baseline.
- Decide strict-mode behaviour and all conditional guards before writing the first hook.
- Estimate worst-case work per fragment. Prefer fixed small sample counts and selective material branches.

For procedural fields, define the low-frequency structure first and use detail layers only to refine it. High-frequency noise cannot rescue a poorly designed large-scale shape.

## Gate 6 — Implement completely and conservatively

- Use exact hook signatures from the current reference.
- Begin from `bloxdDefault*` output.
- Use prefixed helper names and avoid duplicate names across files.
- Keep separate concerns separate: Vertex for geometry, Surface for material output, Light for final lighting, Sky for Earth-sky output, Cloud Texture for the baked cloud field.
- Guard conditional fields/calls and every reachable helper, not merely the call site.
- Handle zero vectors, division, `pow`, alpha, texture IDs, texture rotation, wrap boundaries, and precision. For water/ice, also audit derivative ordering, depth variants, private per-fragment handoff, AO, and fog. For Sky, distinguish native celestial geometry from hide-and-repaint output; for clouds, share one wind-aware world-to-texel transform across sky and ground-shadow hooks and test DDA boundary ordering for block clouds.
- Use only documented functions. Do not declare custom texture/sampler resources or pretend a missing post-process stage exists.

## Gate 7 — Perform static and structural checks

Run the bundled pack validator against the folder and final ZIP:

    python scripts/validate_pack.py path/to/pack
    python scripts/validate_pack.py path/to/final-pack.zip

Then manually review:

- Root `pack.json`, numeric API version, manifest values, encoding, file count, total source size, ZIP size, entry count, duplicate paths, and ZIP features.
- Every hook signature and all accessed struct fields.
- All eight combinations of strict/allow × terrain/liquid/model/sky.
- Reachability of `bloxdTexel`, `bloxdSky`, `bloxdSetCloudCover`, and `bloxdOpaqueBehind`.
- `BLOXD_ALPHA`, `BLOXD_SCENE_DEPTH`, `BLOXD_STRICT`, and `discard` guards.
- Reserved names, unsupported WGSL syntax, module-scope declarations, concatenation collisions, and unsafe arithmetic.

The local pack validator checks packaging/manifest constraints. It is not a WGSL compiler and must never be reported as one.

## Gate 8 — Compile and test in the target environment

When access is available:

1. Run the game's own validator and resolve all diagnostics.
2. Complete browser WebGPU compilation for every supported variant.
3. Load the exact final folder or ZIP through Settings → Shader Pack.
4. Follow the reload instruction and verify the pack reaches its ready state.
5. Test the relevant game policy and scenes. For general-purpose packs, test both strict and allow where possible.
6. Check material/entity exclusions and preserved vanilla rendering.
7. Compare consistent before/after screenshots and check for seams, popping, flicker, clipping, alpha issues, fog mismatch, and frame-time regressions.
8. Modify the algorithm when the result fails the visual criteria, then repeat the affected tests.

When in-game access is unavailable, do not fabricate screenshots, compiler output, a ready status, or FPS measurements. State the verification boundary precisely.

## Gate 9 — Package and report

- Keep `pack.json` at the ZIP root.
- Include only required WGSL files and legitimate pack files; custom shader textures are not supported by this API.
- Validate the exact archive delivered, not merely the source directory.
- Report files changed, hook responsibility, intended visual behaviour, supported and unsupported parts, validation performed, and remaining limitations.
- Distinguish "static review passed", "game validator passed", "browser WebGPU compiled", and "visually confirmed in game". These are separate claims.
