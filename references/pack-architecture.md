# Large-Pack Architecture and Surface-to-Light Data Flow

Use this guide when creating a multi-effect shader pack, splitting source files, sharing calculations between hooks, introducing feature switches, or rebuilding the lighting pipeline. The corresponding source section is `パックの設計` in the bundled Japanese aggregate.

## 1. What the loader actually reads

The ZIP contains `pack.json` and one or more `.wgsl` files. The loader reads **every `.wgsl` file** and concatenates them into one WGSL module in lexicographic path order. It does not require a special entry file, does not implement `#include`, and `pack.wgsl` is not a special entry point. `pack.wgsl` is only a conventional filename used by the reference pack and by the engine's own default pack. A file such as `light.wgsl` may sort before `pack.wgsl` and still use a pack flag declared in `pack.wgsl`.

Author by concern: `common.wgsl` for pure math, `waves.wgsl` / `water.wgsl` for water, `ice.wgsl` for ice, `light.wgsl` for shared lighting, `clouds.wgsl` for cloud bake and sky marching, and any clearly named file for hook adapters. Keep names globally unique because all files become one module. Non-WGSL files such as README notes are ignored by the shader-module concatenation.

**Two different ordering rules apply:**

- WGSL module-scope declarations are generally order-independent. The source specifically calls out module-scope `var` initialization as order-sensitive; do not build dependencies on its file order.
- Preprocessor flags are pack-wide. The preprocessor collects `#define` flags from every WGSL file before it evaluates any `#ifdef` or `#ifndef`. A flag therefore works across files even when its `#define` is in a later-sorting file.

Keep the build/package process reproducible: preserve the source modules, produce a ZIP with `pack.json` at its root, and check the complete set of `.wgsl` paths and the combined module for duplicate names, missing guards, and syntax errors. Do not concatenate the files into one `pack.wgsl` merely to satisfy a supposed entry-file requirement; that requirement does not exist.

## 2. Pack-wide preprocessor switches

A pack can declare its own switches with `#define NAME`. These are authoring-time build choices, not runtime toggles. The reference pack declares `SHADOWS`, `SCENE_DEPTH`, `SPARKLES`, `RINGS`, `ICE_GLINTS`, and `CLOUDS`; each switch guards the feature's constants, helper functions, conditional data fields, and call sites so disabling it removes the whole dependency graph.

The supported directives are exactly `#define`, `#ifdef`, `#ifndef`, `#else`, and `#endif`:

- A `#define` takes one flag name only. It has no numeric/string value; use a WGSL `const` for values.
- All flags are collected across the entire pack before conditional evaluation. Do not require a definition to textually precede its use, even across files.
- An undefined pack flag evaluates false. Commenting out its one definition disables its guarded feature.
- Names beginning with `bloxd` (case-insensitive) are reserved for the engine. Do not define them.
- Do not put `#define` inside `#ifdef`, `#ifndef`, or `#else`. There is no `#elif` or `#undef`; each conditional block may contain at most one `#else`.
- Directives must start a line; unsupported `#` directives fail validation.

These are distinct from engine-owned variant macros:
- `BLOXD_STRICT`: controls strict-mode restrictions such as Vertex hooks and `discard`.
- `BLOXD_ALPHA`: controls the availability of alpha fields.
- `BLOXD_SCENE_DEPTH`: controls Liquid scene-depth access such as `bloxdOpaqueBehind()`.

You may nest a pack switch with an engine variant macro, but do not infer undocumented game identity or field availability from a pack flag. Guard constants and helpers as well as the final call site. Test both feature-on and feature-off builds, then validate all eight engine variants for every shipped configuration.

## 3. Hook coverage is a design choice

The API offers ten standard render hooks (Terrain / Liquid / Model × Vertex / Surface / Light), plus `bloxdSkyLight`, and a separate cloud-bake hook `bloxdCloudTexture`. The reference pack implements six: `bloxdTerrainLight`, `bloxdModelLight`, `bloxdLiquidSurface`, `bloxdLiquidLight`, `bloxdSkyLight`, and `bloxdCloudTexture`.

It deliberately leaves the three Vertex hooks at the engine default (the water animation is carried by analytic normals instead of geometry movement), and also leaves `bloxdTerrainSurface` and `bloxdModelSurface` at the default. This is an important design principle: define only hooks the effect actually needs. Every extra hook expands the code paths and variant combinations that must be reviewed; leaving a hook absent preserves the engine's default behavior for that stage.

## 4. Surface-to-Light handoff with `var<private>`

The source documents the engine's Surface then Light stages as belonging to the same fragment invocation. A module-scope `var<private>` can therefore carry a struct of values such as wave layers, a ripple normal, water thickness, foam, or precomputed sheen from Surface to Light.

Rules:
- It is per-invocation data, not persistent storage: never expect it to survive across fragments, draws, frames, or vertex invocations.
- Private variables are zero-initialized, but relying on that is not a substitute for writing a complete, safe result on every relevant path.
- Assign all fields before every Surface return, including emissive, side-face, and non-feature paths. Initialize optional/conditional fields consistently.
- Wrap fields that only exist in some variants with the correct engine macro, just as the engine conditionally exposes fields on its own IO structs.
- Make sure the matching Light hook only consumes data written by its corresponding Surface path.

## 5. Derivatives and helper-invocation ordering

`dpdx`, `dpdy`, and `fwidth` are fragment-stage tools. The current source documents that the validator automatically negates `dpdy` calls; do not add a second sign inversion.

Derivative operations depend on neighbouring fragment/helper invocations. When a path uses `bloxdOpaqueBehind()` followed by `dpdx` / `dpdy` to reconstruct a background surface normal, compute that derivative-dependent expression before divergent early returns or branches that allow helper invocations to skip it. The water shore-foam example warns that skipping the depth/derivative operation can corrupt quad-shared derivatives.

A reconstructed normal from `cross(dpdx(p), dpdy(p))` may have an unexpected sign due to screen-space conventions. If only a face classification is needed, absolute components may be sufficient; if a signed direction is required, orient it against a known geometric reference and test all visible face orientations.

## 6. A shared lighting pipeline

For multi-material packs, compute material-independent lighting once and let Terrain / Model / Liquid adapters consume it. The reusable result can include:
- `day`: derive general day/night from the luminance of `skyLightColour`, not only from `bloxdSunDirection()`. A world can have daylight even when the sun vector is zero.
- `sunlit`: actual shadow reach where documented; do not confuse `bloxdShadowDirection()` with the sun direction.
- `block`: intentionally processed block and held light.
- `world`: the composed light result before per-face material shading.

Keep these signals distinct. `daylight(light)` answers how bright the fragment's world lighting is; `dayBySun(sun)` answers where the sun is in the sky and is appropriate for a reflected sky or other scene-global celestial colouring. A local fragment's `skyLight` / sky openness may gate whether a reflection is visible, but should not make two differently shadowed ponds reflect two different skies. The water guide has the full decision rule.

The engine composes several light terms using its documented maximum/composition rule rather than a naive sum. A custom pipeline may intentionally use a different composition, but make the change explicit and prevent ambient, sky, and block contributions from being counted twice.

`bloxdShadow()` can include a face-orientation fade as well as obstruction visibility. Dividing out that orientation term is numerically unstable near grazing/back-facing cases; blend back toward an unshadowed fallback when the orientation signal is weak. Use it once per fragment in a shared lighting result, not once in every material effect.

When rebuilding lighting from `surface.colour`, remember that it already contains sampled texture colour, tint, and baked AO. Preserve overlay/enchantment/emission semantics deliberately. If the custom path replaces the engine's final colour, call `bloxdApplyFog` exactly once and last. Do not add a second fog pass to an already-default-lit output.

## 7. Feature cost and modularity

Keep feature switches for expensive work (extra loops, cloud marches, repeated noise, shadow reads), not just decorative terms a compiler removes anyway. Document each tuning constant's units, range, and interaction with other constants. If two materials use the same hash, time-cycle, or lighting analysis, move that pure helper into the common layer.

## 8. Integration checklist

- ZIP contains `pack.json` plus every required `.wgsl`; no special `pack.wgsl` filename is required.
- Every `.wgsl` file is considered in lexicographic path order; module-level `var` initializers do not rely on accidental ordering.
- Pack-wide flags are collected before conditional evaluation; do not impose textual-before-use requirements.
- Every feature switch guards its full dependency graph and compiles when disabled.
- The same fragment's Surface stage writes a complete private state before return and its Light stage reads only that state.
- Derivatives and depth-dependent work execute before divergent early exits.
- All eight engine variants compile; disabling optional switches also compiles.
- Day/night handles worlds without a sun vector; sky brightness and celestial sun height are not conflated.
- Lighting, overlays, emission, AO, grading, and fog are each applied in the intended order and only once.
