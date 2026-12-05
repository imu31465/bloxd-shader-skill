# Large-Pack Architecture and Surface-to-Light Data Flow

Use this guide when creating a multi-effect shader pack, splitting source files for development, sharing calculations between hooks, introducing feature switches, or rebuilding the lighting pipeline. The corresponding source section is `パックの設計` in the bundled Japanese aggregate.

## 1. One loader file, many authoring modules

The Bloxd loader reads one `pack.wgsl` plus `pack.json`; it does not load a directory of WGSL modules. For large packs, author smaller files such as `common.wgsl`, `waves.wgsl`, `water.wgsl`, `ice.wgsl`, `lighting.wgsl`, and `clouds.wgsl`, then concatenate them into the single file that is actually packaged.

Keep the build step deterministic and visible:
- Put feature `#define` switches and shared constants in a predictable first section.
- Put common pure-math helpers in a shared module.
- Keep material-specific functions in their own modules.
- Keep engine hook entry points and hook-specific adapters in one obvious location.
- Check every concatenated output for duplicate names, missing guards, and balanced braces.
- Do not claim the runtime loads multiple `.wgsl` files unless the current loader contract explicitly changes.

Module-scope WGSL declarations are generally not ordered like imperative statements, but preprocessor directives are textual: a `#define` must appear before any `#ifdef` that tests it.

## 2. Compile-time feature switches

Pack-defined switches (`#define CLOUDS`, `#define RINGS`, `#define ICE_GLINTS`) are authoring-time build choices, not runtime toggles. Each enabled/disabled combination is a different source build/package. They are distinct from engine-owned variant macros:
- `BLOXD_STRICT`: controls strict-mode restrictions such as Vertex hooks and `discard`.
- `BLOXD_ALPHA`: controls the availability of alpha fields.
- `BLOXD_SCENE_DEPTH`: controls Liquid scene-depth access such as `bloxdOpaqueBehind()`.

Put all feature-owned constants, helper functions, data fields, and call sites behind the same feature guard. Turning a feature off must remove its full dependency graph, not leave a constant that refers to a missing helper. Test builds with all optional features enabled and with each optional feature disabled; ideally also validate all eight engine variants for each shipped configuration.

## 3. Surface-to-Light handoff with `var<private>`

The source documents the engine's Surface then Light stages as belonging to the same fragment invocation. A module-scope `var<private>` can therefore carry a struct of values such as wave layers, a ripple normal, water thickness, foam, or precomputed sheen from Surface to Light.

Rules:
- It is per-invocation data, not persistent storage: never expect it to survive across fragments, draws, frames, or vertex invocations.
- Private variables are zero-initialized, but relying on that is not a substitute for writing a complete, safe result on every relevant path.
- Assign all fields before every Surface return, including emissive, side-face, and non-feature paths. Initialize optional/conditional fields consistently.
- Wrap fields that only exist in some variants with the correct engine macro, just as the engine conditionally exposes fields on its own IO structs.
- Make sure the matching Light hook only consumes data written by its corresponding Surface path.

## 4. Derivatives and helper-invocation ordering

`dpdx`, `dpdy`, and `fwidth` are fragment-stage tools. The current source documents that the validator automatically negates `dpdy` calls; do not add a second sign inversion.

Derivative operations depend on neighbouring fragment/helper invocations. When a path uses `bloxdOpaqueBehind()` followed by `dpdx` / `dpdy` to reconstruct a background surface normal, compute that derivative-dependent expression before divergent early returns or branches that allow helper invocations to skip it. The water shore-foam example warns that skipping the depth/derivative operation can corrupt quad-shared derivatives.

A reconstructed normal from `cross(dpdx(p), dpdy(p))` may have an unexpected sign due to screen-space conventions. If only a face classification is needed, absolute components may be sufficient; if a signed direction is required, orient it against a known geometric reference and test all visible face orientations.

## 5. A shared lighting pipeline

For multi-material packs, compute material-independent lighting once and let Terrain / Model / Liquid adapters consume it. The reusable result can include:
- `day`: derive general day/night from the luminance of `skyLightColour`, not only from `bloxdSunDirection()`. A world can have daylight even when the sun vector is zero.
- `sunlit`: actual shadow reach where documented; do not confuse `bloxdShadowDirection()` with the sun direction.
- `block`: intentionally processed block and held light.
- `world`: the composed light result before per-face material shading.

The engine composes several light terms using its documented maximum/composition rule rather than a naive sum. A custom pipeline may intentionally use a different composition, but make the change explicit and prevent ambient, sky, and block contributions from being counted twice.

`bloxdShadow()` can include a face-orientation fade as well as obstruction visibility. Dividing out that orientation term is numerically unstable near grazing/back-facing cases; blend back toward an unshadowed fallback when the orientation signal is weak. Use it once per fragment in a shared lighting result, not once in every material effect.

When rebuilding lighting from `surface.colour`, remember that it already contains sampled texture colour, tint, and baked AO. Preserve overlay/enchantment/emission semantics deliberately. If the custom path replaces the engine's final colour, call `bloxdApplyFog` exactly once and last. Do not add a second fog pass to an already-default-lit output.

## 6. Feature cost and modularity

Keep feature switches for expensive work (extra loops, cloud marches, repeated noise, shadow reads), not just decorative terms a compiler removes anyway. Document each tuning constant's units, range, and interaction with other constants. If two materials use the same hash, time-cycle, or lighting analysis, move that pure helper into the common layer.

## 7. Integration checklist

- One packaged `pack.wgsl` is produced from all authoring modules; the final ZIP has that file at the root with `pack.json`.
- Preprocessor definitions appear before use, and every feature switch guards its full dependency graph.
- The same fragment's Surface stage writes a complete private state before return and its Light stage reads only that state.
- Derivatives and depth-dependent work execute before divergent early exits.
- All eight engine variants compile; disabling optional switches also compiles.
- Day/night handles worlds without a sun vector; shadows distinguish light direction from sun direction.
- Lighting, overlays, emission, AO, grading, and fog are each applied in the intended order and only once.
