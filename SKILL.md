---
name: bloxd-shaderpack
description: Create, modify, debug, optimize, validate, and package complete Bloxd.io WebGPU shader packs in WGSL. Use for terrain, water, models, lighting, shadows, sky, clouds, textures, animation, pack.json, and shader errors.
license: CC-BY-SA-4.0
metadata:
  author: imu31465
  version: "1.2.2"
---

# Bloxd.io Shader Pack Development

Use this skill for every request to create, modify, debug, optimize, or explain a Bloxd.io shader pack. When the user asks to make a shader, deliver a complete pack or make the changes in the supplied project. Do not stop at a visual idea, pseudocode, or isolated hook snippet unless the user explicitly asks for that.

The goal is both **valid WGSL for the Bloxd shader-pack loader** and a result that **visually matches the requested effect**. Passing one does not prove the other.

## 1. Establish the target and preserve existing work

1. Inspect the user's pack or repository before changing it. Read the root `pack.json`, every `.wgsl` file, file ordering, existing helpers, and any supplied screenshots or reference images. Preserve unrelated features and the current naming/layout unless there is a concrete reason to change them.
2. Identify which render targets are involved: Terrain, Liquid (water), Model, Earth Sky, cloud texture, or a combination. Do not assume a Terrain hook affects water or block models.
3. Convert the request into explicit visual and technical acceptance criteria before coding. Define what should change, what must remain unchanged, which scene/materials show the effect, and what would count as a visibly successful result. See `references/visual-design.md`.
4. Decide which parts are directly supported by the API, which are approximations, and which are impossible. Explain hard API limits before implementing a substitute.
5. If an important choice is missing but a reasonable default is obvious, choose the default and proceed. Ask only when a choice materially changes the result or cannot be inferred.

## 2. Read and resolve the documentation before coding

The full Japanese source documentation is bundled offline at `references/upstream/ja/00-full.md`. It is the primary local reference. Do not make access to the documentation website a prerequisite for ordinary shader work.

For every non-trivial task:

1. Search the bundled document for the exact hook, function, structure, field, macro, texture ID, diagnostic, guide, or recipe that the implementation will use. Read the complete surrounding section, not just a search-result fragment. When shell search is available, use `rg -n` or an equivalent search; otherwise use file search/read tools.
2. Read `references/api-v5.md`, `references/sky-clouds-sun.md`, `references/visual-design.md`, and `references/agent-workflow.md` as applicable. Follow cross-references into the full bundled documentation.
3. Verify exact signatures, field availability, return values, and hook call-site restrictions from the API reference. Never infer an API from its name.
4. Check the pinned upstream revision when the task depends on a newly added or potentially changed feature. The Japanese bundle was refreshed on 2026-12-04 from upstream `main` at `b8523dc4ba0ff59f2f39413c614d09d732e7d628`. This includes the Japanese parity and shadow-guide corrections from the preceding `e036a4c` update. `references/upstream/SOURCE_REVISION.json` records the checked source commit and tree; this is a documentation check, not evidence that the live game runtime was inspected.
5. Resolve conflicting documentation in this order:
   - The actual target game's live shader validator/header and compilation result, when available.
   - The current API v5 reference pages for hooks, functions, structures, variants, restrictions, texture API, lighting, and pack format.
   - The bundled Japanese source snapshot.
   - Guides and recipes, after checking their code against the current API pages.
   - Internals/reverse-engineering notes, which are hypotheses or build-specific observations unless separately verified.
6. Do not blindly copy examples. The bundled source includes research notes and some older guide material that can conflict with v5. In particular, reject obsolete `engineColour`, `BLOXD_LIGHTING`, `blockFlags`, v4 hooks, and unsupported fields. Re-derive any recipe that disagrees with the current API contract. Check every copied normalization, division, conditional expression, and type conversion for zero/NaN hazards.

Source project for attribution and update checks:

- Repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs
- Japanese docs: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/README/
- English docs: https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/en/README/

The documentation is unofficial and AI-assisted. A documentation example is not proof that code compiles on the target game build.

## 3. Select the correct hook

There are ten standard hooks: Terrain / Liquid / Model × Vertex / Surface / Light, plus `bloxdSkyLight`. `bloxdCloudTexture` is a separate optional bake hook. An omitted hook preserves the engine default for that stage; however, defining `bloxdCloudTexture` is mandatory if the pack calls `bloxdCloudTexel`, `bloxdCloudSignedDistance`, or `bloxdCloudSignedDistanceAhead`.

| Target | What it renders | Choose these hooks |
|---|---|---|
| Terrain | Blocks except water and block models | `bloxdTerrainSurface` for material colour/alpha/emission; `bloxdTerrainLight` for final lighting; `bloxdTerrainVertex` for vertex displacement in allow mode only |
| Liquid | Water | `bloxdLiquidSurface`, `bloxdLiquidLight`; `bloxdLiquidVertex` only for allow-mode geometry changes |
| Model | Block models, items, players, mobs, NPCs, armour, cosmetics | `bloxdModelSurface`, `bloxdModelLight`; `bloxdModelVertex` only for allow-mode geometry changes |
| Earth Sky | Earth sky colour | `bloxdSkyLight` |
| Clouds | The engine's cloud field | `bloxdCloudTexture` plus the documented cloud-texture accessors and Sky coverage control |

Important: if Liquid hooks are absent, Terrain hooks do not take over water. Model hooks affect far more than placed block models; filter with `flags` when needed. Sky hooks do not control skyboxes or the geometry of the sun, moon, or stars.

## 4. Non-negotiable API and WGSL rules

The documented target is shader-pack API v5. Confirm this against the target build when possible.

### Pack and hook contract

- The archive must contain `pack.json` at its root and at least one `.wgsl` file. The loader accepts 1–256 WGSL files. `apiVersion` is the JSON number `5`, not the string `"5"`. `name` must be a non-empty string. `description`, when supplied, must be non-empty. `keepCircleShadows` is an optional boolean.
- Packs contain WGSL, not GLSL. Do not emit JavaScript, shader includes, external network requests, or custom runtime code as if the loader supported them.
- Hook signatures must match the current reference exactly. Hook inputs are read-only. Copy to a `var` before changing a value.
- Do not construct output structs directly and do not declare uninitialized output structs. Start from the matching default helper: `bloxdDefaultVertex`, `bloxdDefaultSurface`, `bloxdDefaultLight`, or `bloxdDefaultSkyLight`. Do not substitute a `BloxdSurface` value for the distinct `BloxdLight` return type.
- Do not declare your own textures or samplers. The engine binds its resources. Use the documented texture API, built-in noise, or cloud-texture hook.
- Do not declare custom identifiers beginning with `bloxd`. Use a distinctive pack prefix such as `pack` or `sp`. Keep helper names unique because all WGSL files are concatenated into one module in lexicographic path order.
- `bloxdTexel`, `bloxdTextureSize`, and `bloxdTexelNeighbourhood` are Surface / Light facilities, not Vertex or Sky facilities. `bloxdSky` is callable from Surface / Light, not from `bloxdSkyLight`. `bloxdSetCloudCover` is callable only from `bloxdSkyLight`.
- `bloxdOpaqueBehind()` is available only in Liquid variants and must be guarded by `#ifdef BLOXD_SCENE_DEPTH`. Keep every function that can reach it inside the same guard.
- `BLOXD_LIGHTING` was removed in v5. Use the runtime function `bloxdLit()`.

### Eight required compile variants

The loader validates all eight combinations:

- `allow.terrain`, `allow.liquid`, `allow.model`, `allow.sky`
- `strict.terrain`, `strict.liquid`, `strict.model`, `strict.sky`

| Guard | Present in | Required treatment |
|---|---|---|
| `#ifndef BLOXD_STRICT` | allow variants only | Put each Vertex hook and all code reachable only from it behind this guard. Also guard `discard`. |
| `#ifdef BLOXD_ALPHA` | all allow variants (including `allow.sky`) and all Liquid variants | Guard every read/write of `BloxdSurface.alpha` where that field is used. |
| `#ifdef BLOXD_SCENE_DEPTH` | all Liquid variants | Guard every call to `bloxdOpaqueBehind()` and the call graph that reaches it. |

Do not assume a definition available in one variant exists in another. `BLOXD_STRICT` controls whether Vertex hooks and `discard` are allowed; `BLOXD_ALPHA` controls a conditional struct field; `BLOXD_SCENE_DEPTH` controls Liquid scene-depth access.

### Other WGSL restrictions

- Do not use `@` attributes, `enable`, `requires`, `override`, atomics, or f16 types.
- Do not use `@builtin` inputs such as `fragCoord` or `vertex_index`; they are not exposed by this pack API.
- Do not declare module-scope `let`; use module-scope `const` or `var`.
- Preprocessor support is limited to `#define NAME` (no value), `#ifdef`, `#ifndef`, `#else`, and `#endif`. Put directives at the start of a line.
- `discard` is forbidden in strict variants. Do not rely on it for a general-purpose pack.
- Do not use undocumented internal helpers such as `bloxdFragmentBlockPosition` in new work. Prefer documented `flags` or `bloxdWorldPosition`.
- Do not assume familiar GLSL functions, implicit casts, constructors, or operator precedence. Write valid WGSL types explicitly and parenthesize bitwise expressions.

## 5. Coordinates, flags, textures, lighting, and time

### Coordinate spaces

- Render positions are camera-relative and may shift as the player moves. For world-anchored patterns, use `bloxdWorldPosition(position)` or the documented render-offset conversion.
- Use `localPosition` for model-local effects. It is zero for Terrain and Liquid.
- Use UV coordinates only for texture-local effects. Respect `textureRotation` and mip level when sampling.
- Do not use render-space coordinates for a persistent world pattern; check chunk/origin boundaries for visible swimming or popping.
- `bloxdSeconds()` is elapsed page time, not the world's day/night clock. The documented game has no moving day/night cycle; the default sun, moon, and stars remain static during a session. `bloxdSunDirection()` can be zero when the sun is absent, while `bloxdShadowDirection()` follows the light that actually casts engine shadows (sun or moon); do not treat them as interchangeable.

### Built-in noise and periodicity

- The eight documented `bloxd*Noise*` functions are available from hooks and module-scope functions; the cloud bake hook may also use them. Check `references/api-v5.md` and the bundled Functions page for exact signatures and repetition behaviour.
- Prefer `bloxdGradientNoise2dPeriodic` when a 2D field must tile at a chosen period. `bloxdGradientNoise4d` can make a seamless time loop by mapping time around a circle in its final two coordinates.
- Do not assume the built-in non-periodic-looking functions are aperiodic: the value-noise family repeats every 256 units; `bloxdGradientNoise2d` has an approximately 209-unit diagonal repeat and `bloxdGradientNoise3d` an approximately 34-unit shortest diagonal repeat. These periods can create obvious repetition in a 512×512 cloud bake or a world-space material.
- For any repeated field, choose the sampling scale and explicit period together. Verify both axes and corners at the exact 512-texel cloud boundary rather than assuming a visually seamless noise call automatically tiles.

### Flags and textures

- `BloxdFlags` is a set of independent booleans, not a mutually exclusive enum. Multiple flags may be true at once; for example, sandstone may be both `sand` and `rock`, and Rocky Dirt may be both `dirt` and `rock`. Do not write mutually exclusive `else` chains unless that is intentional.
- Model hooks see placed block models, held/dropped/thrown items, lifeforms, armour, and cosmetics. Use `placed`, `held`, `dropped`, `thrown`, `lifeform`, `slab`, `stairs`, and `flat` to target the intended subset.
- `surface.colour` already includes sampled texture colour, tint, and baked AO. Preserve it as the baseline instead of accidentally multiplying the same texture/tint/AO twice.
- `textureId == 0` can mean a model's own texture (such as a player or mob skin), not simply "no texture". `bloxdTexel` behaves according to the rendering pipeline. Named `bloxdTextureId*` constants identify atlas textures only.
- `bloxdTexel` applies the current face's `textureRotation` even when another texture ID is sampled. Account for this when sampling another atlas texture. Read the texture API before writing texture effects.

### Lighting and shadows

- For additive or modest lighting changes, start from `bloxdDefaultLight(surface, light)` and modify its colour. This preserves the engine's overlay, enchantment, lighting, emission, and fog order.
- When replacing lighting, deliberately account for `bloxdLitColour`, `bloxdShading`, `bloxdWorldLight`, `surface.emission`, and fog. Emission is added after lighting and before fog in the default path. Do not double-apply fog to an already fogged default result.
- `bloxdLit()` is a runtime boolean. When lighting is off, use a deliberate fallback, usually the default light path.
- Use `bloxdShadow()` for engine-computed sun/moon shadowing and `bloxdShadowDirection()` for the shadow-casting light direction. These are distinct from merely reading `skyLight`.
- `bloxdAirShadow(t)` and `bloxdAirShadowSteps(offset, count)` are limited view-ray shadow samples, not a custom shadow map.
- Check `length(bloxdSunDirection())` before normalizing. Never rely on `select()` to protect an invalid division or normalization: WGSL expressions passed to `select` can still be evaluated. Use an explicit `if` branch for zero-sensitive calculations.

## 6. Sky, clouds, and hard capability limits

- `bloxdSkyLight(sky)` changes Earth-sky colour. The engine draws fog, stars, sun, and moon over it afterward.
- `BloxdSkyIn.sunOpacity`, `moonOpacity`, and `starOpacity` are input observations, not writable geometry controls.
- The documented hooks cannot reshape, resize, texture, replace, or directly recolour the actual sun disc, moon, or stars. They also cannot replace the skybox. Do not promise a diamond sun, custom sun sprite, custom moon, or space skybox.
- `bloxdSetCloudCover(cover)` changes cloud coverage from 0 (clear) to 1 (fully covered); it does not create a custom cloud shape by itself.
- If any cloud-texture accessor is used, define `bloxdCloudTexture(texel: vec2i) -> f32`; the engine bakes the 512×512 field once per texel outside the normal render pass. Its scalar values are classified by sign: values above 0 are one cloud-field class, while zero and negative values are the other. `bloxdCloudTexel`, `bloxdCloudSignedDistance`, and `bloxdCloudSignedDistanceAhead` read that baked field using integer `vec2i` texel coordinates; the signed-distance helper reports texel-space distance to the nearest opposite class, capped at ±16, and returns 0 where the engine cannot determine it. Make the field periodic over the full texture size. Offset read coordinates to move the pattern; do not assume the bake regenerates every frame. Because the accessors take integer coordinates, do not claim fractional-texel motion from a float offset. For sub-texel movement, verify the accessors are permitted in the intended hook and interpolate adjacent integer samples yourself; otherwise use integer texel steps.
- In the bake hook, use only the documented available noise functions. Texture accessors, derivatives, `discard`, frame-uniform helpers such as `bloxdEyePosition`, and `bloxdWorldPosition` are unavailable.
- For cloud work, implement coherent large masses, open gaps, smooth edges, multi-scale detail, and stable motion. A single hard-threshold noise layer usually reads as speckle/camouflage, not clouds. See `references/visual-design.md`.

Other important limitations: no custom textures/samplers, no general-purpose screen-space or post-process hook, no scene-colour input, no general scene-depth input, no custom shadow map, no true SSR/refraction, and no post-process bloom/DOF/chromatic aberration. `bloxdOpaqueBehind()` is a Liquid-only depth query and does not grant general scene depth. See the bundled Constraints guide before promising these effects.

## 7. Design and implement

Follow `references/agent-workflow.md` and `references/visual-design.md`.

1. Write a short design plan: visual criteria, target hooks, coordinate spaces, relevant API, strict-mode constraints, expected cost, and known approximations.
2. Start with the smallest working baseline. Preserve default output wherever possible and add only the hooks the requested effect needs.
3. Implement the effect as a coherent system, not a pile of unrelated constants. Name exposed tuning constants clearly and define their units/ranges in comments.
4. Keep geometry displacement, surface material changes, and final-light changes separate. Do not put every effect into a Light hook by default.
5. Make the smallest coherent change to an existing pack. Preserve its current functions and behaviour unless the task explicitly replaces them.
6. For multi-file packs, split by concern only when useful; remember files are concatenated lexicographically and duplicate declarations collide.
7. Use conservative defaults and clamp values where needed. Check zero-length vectors, divisions, `pow` inputs, coordinate wrapping, alpha, and out-of-range sampling.
8. Optimize only after the intended visual effect exists. Reduce expensive noise, loops, derivatives, texture samples, and distance work based on actual profiling rather than speculation.

## 8. Validation is a gate, not a claim

Perform the strongest checks the available environment permits, in this order:

1. Run `python scripts/validate_pack.py <pack-folder-or-zip>` for manifest, archive, encoding, and documented size-limit checks. It requires one or more `.wgsl` files and checks every included file for UTF-8.
2. Review the complete WGSL source for exact signatures, field availability, preprocessor guards, call-site reachability, reserved names, language restrictions, duplicate declarations, and safe arithmetic.
3. Validate all eight API variants. The local pack validator does not compile WGSL; the target game's validator is authoritative.
4. Compile in the real browser/WebGPU environment or use the target game's shader-pack loader when available. Fix every error and repeat the full eight-variant check.
5. Load the pack from Settings → Shader Pack. After selecting it, reload the page when the loader requests it; confirm the ready status.
6. Compare the actual result to the acceptance criteria in multiple relevant scenes. For example, check different materials, day/night or shadow conditions, water angles/shoreline, model categories, and chunk/origin boundaries as relevant. Record FPS before/after when the effect is expensive.
7. If the result is technically valid but visually wrong, revise the algorithm. Do not mark it complete merely because it compiled or resembles the idea in your imagination.

Never claim static validation, WebGPU compilation, in-game loading, visual confirmation, or performance testing unless that specific check was actually performed. If access to the game is unavailable, deliver the best complete pack and state exactly which checks remain unperformed. The final answer must distinguish static review from actual in-game verification.

## 9. Delivery requirements

For a creation request, provide a complete usable structure, usually:

    my-pack/
    ├── pack.json
    └── pack.wgsl

Include any additional `.wgsl` files only when useful. Put `pack.json` at the root of the final ZIP, not inside an extra wrapper folder. Validate the final folder and the exact ZIP that is delivered.

Report the exact files created or changed, what each hook does, how the visual criteria were addressed, the validation level actually achieved, and any unimplemented API-limited feature. Do not leave TODO placeholders or silently substitute an unrelated effect.

## 10. Source attribution

This skill is adapted from the Bloxd.io shader-pack documentation by imu31465. The source documentation is licensed CC BY-SA 4.0; this skill is distributed under the same license. Retain attribution and apply CC BY-SA 4.0 to adaptations.
