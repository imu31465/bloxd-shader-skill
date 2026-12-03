---
name: bloxd-shaderpack
description: Create, modify, debug, optimize, validate, and package Bloxd.io WebGPU shader packs using WGSL and the current shader-pack API. Use for any Bloxd shaderpack request involving terrain, water, models, lighting, shadows, sky, clouds, textures, animation, pack.json, or shader errors.
license: CC-BY-SA-4.0
metadata:
  author: imu31465
  version: "1.0.0"
---

# Bloxd.io Shader Pack Development

Use this skill whenever the task concerns a Bloxd.io shader pack. Produce working pack files, not just conceptual shader snippets, unless the user explicitly asks for an explanation only.

## 1. Establish the actual target before coding

1. Inspect the user's existing pack or repository first. Preserve working code, file naming, and unrelated features. Do not replace an existing pack wholesale merely to add one effect.
2. Determine which render target and visual result the request concerns: Terrain, Liquid (water), Model, Earth Sky, cloud coverage/texture, or a combination.
3. Translate visual language into concrete shader behavior. For example, "soft realistic clouds" requires coherent cloud masses, layered detail, controlled edges, and lighting variation; a flat random-noise threshold is not an adequate result.
4. Check feasibility against the current API before promising an effect. Explain a hard API boundary briefly and implement the closest honest alternative.
5. Ask a question only when a missing choice would materially change the implementation. Otherwise choose sensible defaults and proceed.

## 2. Consult the bundled source documentation

The full Japanese source documentation is included in this skill repository at `references/upstream/ja/00-full.md`. It is the generated aggregate of all 83 Japanese source pages and is available offline. Normal shader creation, implementation, and debugging must use this bundled document first; do not make access to the documentation website a prerequisite.

Before non-trivial work:

1. Search `references/upstream/ja/00-full.md` for the relevant hook, API symbol, field, diagnostic, feature, or visual effect.
2. Read the surrounding section and the associated examples or caveats. The document contains the Getting Started, API Reference, Guides, Recipes, Troubleshooting, Internals, and History material.
3. Consult `references/api-v5.md`, `references/sky-clouds-sun.md`, and `references/validation-and-packaging.md` for the skill's condensed implementation rules.
4. Read `references/upstream-sync.md` when checking the pinned source revision or when the bundled docs may be outdated.

The upstream project is retained as the source of truth for updates and attribution:

- Repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Japanese documentation: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/README/
- English documentation: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/en/README/

Only consult live upstream pages when checking for changes or updating the bundle, not as the only source for ordinary development. The website and source repository can temporarily differ during publication; inspect the latest source revision and report discrepancies rather than silently mixing versions.

Treat API references and the engine-provided header as the supported contract. Treat `internals/` material as implementation research, not a promise that private implementation details are stable. Use the English edition when a Japanese explanation is unavailable.

The documentation is unofficial and AI-assisted. Never claim that a shader is verified merely because it follows an example in the docs; real in-game loading and WebGPU compilation are the final check.

## 3. Non-negotiable API rules

The current documented target is WebGPU shader-pack API v5. Re-check the source docs for changes before relying on this snapshot.

- `pack.json` must be a JSON object at the archive root. `apiVersion` must be the JSON number `5`, not the string `"5"`. `name` must be a non-empty string. Do not add unsupported manifest fields and assume they have an effect.
- Packs are WGSL, not GLSL. Pack code cannot run JavaScript or make network requests.
- The nine material hooks are Terrain / Liquid / Model × Vertex / Surface / Light. The tenth standard hook is `bloxdSkyLight`. `bloxdCloudTexture` is an additional optional bake hook, required when using the cloud-texture accessors.
- All eight variants must validate: `strict` and `allow` × `terrain`, `liquid`, `model`, and `sky`.
- Most games use strict policy. Vertex hooks are forbidden in strict variants; put each vertex-hook definition and all code reachable only from it behind `#ifndef BLOXD_STRICT`. Do not make general pack behavior depend on vertex movement.
- `BLOXD_ALPHA` is conditional. Guard accesses to `BloxdSurface.alpha` with `#ifdef BLOXD_ALPHA`.
- `BLOXD_SCENE_DEPTH` is defined for Liquid variants. Guard `bloxdOpaqueBehind()` with `#ifdef BLOXD_SCENE_DEPTH`, and keep its call graph out of other variants.
- `BLOXD_LIGHTING` was removed in v5. Use the runtime function `bloxdLit()`.
- Do not declare your own identifiers beginning with `bloxd`, except for the documented hook names. Use a distinct prefix such as `pack` or `sp` for helpers and constants.
- Do not declare your own textures or samplers. Use the supported texture API, built-in noise functions, or cloud-texture hook as appropriate.
- Do not construct output structs directly or leave them uninitialized. Start from `bloxdDefaultVertex`, `bloxdDefaultSurface`, `bloxdDefaultLight`, or `bloxdDefaultSkyLight`; modify a mutable copy. A Light hook may also begin with a copy of its first `BloxdSurface` argument where the documented API permits it.
- Hook signatures and field availability must match the current API exactly. Do not assume a field exists in all variants.
- `bloxdTexel`, `bloxdTextureSize`, and `bloxdTexelNeighbourhood` are Surface / Light facilities, not Vertex or Sky facilities. `bloxdSky` is callable from Surface / Light, not from the Sky hook. `bloxdSetCloudCover` is callable only from `bloxdSkyLight`.

## 4. Sky, clouds, and sun: distinguish what is controllable

This distinction is essential; never promise that a shader pack can reshape the sun.

- `bloxdSkyLight(sky: BloxdSkyIn) -> BloxdSky` controls the colour of the Earth sky. A safe starting point is `bloxdDefaultSkyLight(sky)`, followed by deliberate changes to its `colour`.
- The Sky hook does **not** control skyboxes or the actual sun, moon, and star geometry. Those are drawn after the hook. Their opacity fields in `BloxdSkyIn` are observations, not writable controls over their shape.
- A sun disc cannot be made diamond-shaped, stretched, replaced with a custom texture, or directly recoloured through the documented shader-pack hooks. State this limitation plainly. Do not fake a claimed sun replacement with an unrelated screen-space effect.
- Cloud coverage can be controlled from the Sky hook using `bloxdSetCloudCover(cover)`, where 0 is clear and 1 is full cover; the last call wins. The engine draws celestial objects only in the remaining clear portions.
- The optional `bloxdCloudTexture(texel: vec2i) -> f32` hook creates a 512×512 cloud texture once per texel outside the normal render pass. Use `bloxdCloudTexel`, `bloxdCloudSignedDistance`, and `bloxdCloudSignedDistanceAhead` to read it. Make the bake function periodic over 512 texels to avoid seams; animate by offsetting lookups rather than assuming the baked texture updates every frame.
- The cloud-texture hook has a restricted call environment: built-in noise functions are available, but texture accessors, derivatives, `discard`, frame-uniform helpers (such as `bloxdEyePosition`), and `bloxdWorldPosition` are not.
- `bloxdSky(direction)` samples sky colour for effects such as approximate sky reflections from Surface / Light hooks. It does not grant control over celestial geometry.
- Use the eight documented noise functions where appropriate: `bloxdValueNoise2d`, `bloxdValueNoise2dLattice`, `bloxdValueNoise3d`, `bloxdValueNoise2dSlope`, `bloxdGradientNoise2d`, `bloxdGradientNoise2dPeriodic`, `bloxdGradientNoise3d`, and `bloxdGradientNoise4d`. Verify their exact signatures in the current Functions reference before use.

For cloud visuals, build coherent large-scale forms first, then add smaller detail. Use smooth density transitions and avoid isolated speckles, harsh binary cutouts, or a single unlayered noise field unless explicitly requested.

## 5. Coordinate, time, lighting, and shadow rules

- Use `bloxdWorldPosition(position)` when an effect must remain anchored to world coordinates. Render coordinates are kept near the camera and can shift as the player moves.
- `bloxdSeconds()` is elapsed page time, not the world's day/night clock. Do not assume it creates a day/night cycle.
- `bloxdSunDirection()` can be zero when there is no sun. Check its length before normalizing. The moon direction is documented as the opposite vector, but meaningful movement depends on the world actually updating its sun direction.
- Prefer `bloxdShadow()` and `bloxdShadowDirection()` for engine-provided sun/moon shadow information. `bloxdAirShadow(t)` and `bloxdAirShadowSteps(offset, count)` support limited view-ray shadow approximations; they do not expose a custom shadow map.
- Preserve the engine's lighting, fog, emission, enchantment, and overlay behavior unless the request calls for replacing it. If rebuilding a Light hook, account for emission and apply fog in the correct place; consult the Lighting reference rather than guessing.

## 6. Implementation workflow

1. **Inspect**: read all existing `pack.json` and `.wgsl` files. Check file order, helper names, current API version, and any existing errors.
2. **Plan**: map each requested effect to a supported hook and identify strict-mode, alpha, depth, texture, and performance constraints.
3. **Implement**: make the smallest coherent change. Keep helper names collision-resistant. Separate files by concern when useful, remembering that all WGSL files are concatenated into one module in path order.
4. **Review statically**: verify signatures, types, conditional fields, allowed call sites, reserved names, WGSL syntax, and the full eight-variant matrix.
5. **Package**: provide a root-level `pack.json` and the necessary `.wgsl` files. Keep the archive within the current documented limits (currently: 256 WGSL files, 256 KB total WGSL source, 64 KB manifest, 32 MB ZIP, 1,024 ZIP entries). Use UTF-8 and avoid duplicate ZIP paths, Zip64, split, or encrypted archives.
6. **Test in game**: load the folder or ZIP in Settings → Shader Pack, inspect the loader's errors, reload the page, confirm the ready status, and test both strict and allow games where relevant. Confirm the visual result in the actual target environment.
7. **Report honestly**: distinguish code review from actual in-game verification. List files changed, what each effect does, what could not be tested, and any API limitations.

## 7. Output expectations

For a creation request, deliver a complete usable pack structure, not only a code fragment:

```text
my-pack/
├── pack.json
├── pack.wgsl
└── [optional additional .wgsl files]
```

Include full contents for created or modified files when working outside a directly editable repository. When editing a repository, make the changes in place and summarize the exact paths. Prefer a minimal working baseline before layering complex effects. Do not mark TODO placeholders as completed features.

For visual requests, judge the result against the requested visual language, not just whether WGSL compiles. If the result is technically valid but visually unlike the request, revise the algorithm rather than defending it.

## 8. Source attribution

This skill is adapted from the Bloxd.io shader-pack documentation by imu31465. The source documentation is licensed CC BY-SA 4.0; this skill is distributed under the same license. Credit the source when redistributing or adapting this material.