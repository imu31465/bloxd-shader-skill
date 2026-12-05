# Bloxd Shader Pack API v5 — Working Reference

The full Japanese source documentation is bundled at `references/upstream/ja/00-full.md`. Use it as the detailed offline reference. This file is the task-oriented index, not a replacement for exact signatures and field definitions. Check live upstream source and the target game's validator when the task depends on recently changed behaviour.

## Source precedence

1. Target game's current validator/header and actual compile result.
2. Current v5 API pages: hooks, functions, structures, variants, restrictions, texture API, lighting, and pack format.
3. The bundled Japanese source snapshot.
4. Guides and recipes only after checking their snippets against the current API.
5. Internals/reverse-engineering notes are build-specific evidence, not a stable public contract.

Do not copy older examples blindly. Reject obsolete `engineColour`, `BLOXD_LIGHTING`, `blockFlags`, v4 hook signatures, and undocumented helpers. `guides/realism.md` contains older conflicting notes; use current `api/lighting.md` and v5 `recipes/realism.md` as the contract and re-check each snippet.

## Loader and preprocessor contract

The ZIP contains `pack.json` and one or more `.wgsl` files. The loader reads **all** `.wgsl` files (1–256) and concatenates them into a single module in lexicographic path order. `pack.wgsl` is a conventional name, not a special entry point; no specific WGSL filename is required. Non-WGSL files are ignored by the shader-module concatenation.

Pack-defined `#define` flags are collected pack-wide: the preprocessor collects `#define` flags from every WGSL file before it evaluates any `#ifdef` or `#ifndef`. A flag can therefore be declared in a later-sorting file or after its use; an undefined pack flag evaluates false. Only `#define NAME`, `#ifdef`, `#ifndef`, `#else`, and `#endif` are supported. `#define` accepts a flag name only (no value) and cannot be nested inside a conditional. Names beginning with `bloxd` are reserved case-insensitively; `#elif` and `#undef` are unsupported; a conditional block may contain only one `#else`. Put directives at the start of a line.

## Hooks and render targets

Ten standard hooks: nine material hooks plus Earth Sky. One optional cloud-bake hook is separate.

| Target | Vertex | Surface | Light |
|---|---|---|---|
| Terrain | `bloxdTerrainVertex(BloxdVertexIn) -> BloxdVertex` | `bloxdTerrainSurface(BloxdSurfaceIn) -> BloxdSurface` | `bloxdTerrainLight(BloxdSurface, BloxdLightIn) -> BloxdLight` |
| Liquid | `bloxdLiquidVertex(BloxdVertexIn) -> BloxdVertex` | `bloxdLiquidSurface(BloxdSurfaceIn) -> BloxdSurface` | `bloxdLiquidLight(BloxdSurface, BloxdLightIn) -> BloxdLight` |
| Model | `bloxdModelVertex(BloxdVertexIn) -> BloxdVertex` | `bloxdModelSurface(BloxdSurfaceIn) -> BloxdSurface` | `bloxdModelLight(BloxdSurface, BloxdLightIn) -> BloxdLight` |
| Earth Sky | — | `bloxdSkyLight(BloxdSkyIn) -> BloxdSky` | — |
| Cloud bake | — | — | `bloxdCloudTexture(vec2i) -> f32` |

Targets:
- Terrain excludes water and block models.
- Liquid is water. Without Liquid hooks, Terrain hooks do not run for water.
- Model includes block models, items, players, mobs, NPCs, armour, and cosmetics.
- Sky means Earth sky only, not skyboxes or celestial geometry.

## Eight compile variants

The loader validates strict / allow × terrain / liquid / model / sky:

| Variant | `BLOXD_STRICT` | `BLOXD_ALPHA` | `BLOXD_SCENE_DEPTH` |
|---|---:|---:|---:|
| allow.terrain | — | yes | — |
| allow.liquid | — | yes | yes |
| allow.model | — | yes | — |
| allow.sky | — | yes | — |
| strict.terrain | yes | — | — |
| strict.liquid | yes | — | yes |
| strict.model | yes | — | — |
| strict.sky | yes | — | — |

- Put every Vertex hook and code reachable only from it behind `#ifndef BLOXD_STRICT`.
- `discard` is also allow-only; guard it or do not use it.
- Guard every `BloxdSurface.alpha` access with `#ifdef BLOXD_ALPHA`.
- Guard all calls and reachable helpers for `bloxdOpaqueBehind()` with `#ifdef BLOXD_SCENE_DEPTH`.
- `BLOXD_LIGHTING` was removed. Use `bloxdLit()` at runtime.

## Important v5 functions

Confirm exact signatures in the bundled Functions page before use.

| Function | Meaning / restriction |
|---|---|
| `bloxdDefaultVertex` | Safe default Vertex output |
| `bloxdDefaultSurface` | Safe default Surface output; preserves enchantment/overlay fields |
| `bloxdDefaultLight` | Engine lighting + emission + fog |
| `bloxdDefaultSkyLight` | Engine Earth-sky colour |
| `bloxdLit()` | Runtime lighting-enabled check |
| `bloxdEyePosition()` | Camera render position |
| `bloxdRenderOffset()` | Render-to-world integer offset |
| `bloxdWorldPosition(position)` | Converts render position to world position; f32 precision may decline far from origin |
| `bloxdSeconds()` | Elapsed page time, not world clock |
| `bloxdSunDirection()` | May be zero; test length before normalize |
| `bloxdShadowDirection()` | Direction of the light that casts engine shadows |
| `bloxdShadow()` | Engine-computed shadow factor; not a shadow map |
| `bloxdAirShadow(t)` | Shadow sample along camera-to-fragment ray |
| `bloxdAirShadowSteps(offset, count)` | Average of multiple air-shadow samples in one helper call |
| `bloxdSky(direction)` | Sample sky colour from Surface / Light only, never from Sky hook |
| `bloxdSetCloudCover(cover)` | Sky hook only; last call wins; 0 clear to 1 full cover |
| `bloxdTexel(...)` | Texture sample in Surface / Light only |
| `bloxdTextureSize(...)` | Texture dimensions in Surface / Light only |
| `bloxdTexelNeighbourhood(...)` | 3×3 texture neighbourhood in Surface / Light only |
| `bloxdOpaqueBehind()` | Liquid variant only; guard with `BLOXD_SCENE_DEPTH` |

## Cloud texture constant and accessor semantics

`bloxdCloudTextureSize` is a compile-time `i32` constant with value `512` (not a function). The bake hook returns one scalar per texel. Values above zero form one class; zero and negative values form the other. Cloud accessors use integer `vec2i` coordinates and wrap across the 512×512 field.

`bloxdCloudSignedDistance` is measured in texels, is negative in the positive-valued class, positive in the other class, and is capped at ±16. A zero result can also mean that the engine could not determine the distance. `bloxdCloudSignedDistanceAhead(texel, direction)` measures in the forward direction and can skip up to `abs(r)-1` texels while marching.

## Fragment derivatives and private per-fragment data

`dpdx`, `dpdy`, and `fwidth` are fragment-stage tools for Surface / Light, not Vertex. The current source documents that the validator automatically negates `dpdy` calls; do not add a second sign inversion. Derivative-dependent calculations that use neighbouring helper invocations must be reached before divergent early returns, especially when reconstructing an opaque-behind normal for shore foam.

WGSL `var<private>` is available for per-fragment Surface-to-Light handoff in the documented generated fragment pipeline. It is not cross-frame or cross-draw storage. Write a complete safe struct on every Surface path before return; guard optional fields using the same engine macros as the corresponding IO fields.

## Frame inputs, engine bindings, and noise

Frame-wide helpers such as `bloxdEyePosition`, `bloxdRenderOffset`, `bloxdSunDirection`, `bloxdShadowDirection`, and `bloxdSeconds` read the engine-owned `bloxdPackInputs` uniform. It is 80 bytes at group 3 / binding 0 and carries the frame time, lighting state, render offset, sun direction, eye position, and shadow direction. The engine also owns the group-3 texture and storage bindings. Packs must not declare or rebind these resources; use the documented helper functions instead. These frame-wide helpers are available to ordinary hooks and module-scope functions, but not inside `bloxdCloudTexture`.

The documented noise functions are available to all ordinary hooks and module-scope functions. The cloud bake hook may use noise too, subject to its separate restrictions:

| Function | Signature | Repeat / use |
|---|---|---|
| `bloxdValueNoise2d` | `(vec2f) -> vec4f` | Four independent 0–1 channels; repeats every 256 units on both axes |
| `bloxdValueNoise2dLattice` | `(vec2i) -> vec4f` | Integer lattice values; repeats every 256 units |
| `bloxdValueNoise3d` | `(vec3f) -> vec4f` | Four channels; repeats every 256 units on each axis |
| `bloxdValueNoise2dSlope` | `(vec2f) -> vec3f` | Value noise plus x/y slope in one read |
| `bloxdGradientNoise2d` | `(vec2f) -> f32` | Simplex-style noise; approximately 209-unit diagonal repeat |
| `bloxdGradientNoise2dPeriodic` | `(vec2f, vec2f, vec2i) -> vec2f` | Two independent channels; explicit positive x/y tile periods and seed |
| `bloxdGradientNoise3d` | `(vec3f) -> f32` | Simplex-style noise; shortest diagonal repeat approximately 34 units |
| `bloxdGradientNoise4d` | `(vec4f) -> f32` | Useful for seamless time loops by placing time on a circle in the final two coordinates |

The built-in periods matter when creating large worlds or a 512×512 cloud bake: even a seamless texture boundary can contain visible internal repetition. Prefer the explicitly periodic 2D function when a known tile period is required, and test the actual boundary at the scale used by the shader. See the full Functions page for exact channel semantics and caveats.

Cloud accessors (`bloxdCloudTexel`, `bloxdCloudSignedDistance`, and `bloxdCloudSignedDistanceAhead`) require a defined `bloxdCloudTexture(texel: vec2i) -> f32` bake hook. The bake runs outside the render pass, once per texel, and cannot call frame-wide helpers such as `bloxdEyePosition`, `bloxdWorldPosition`, texture accessors, derivatives, or `discard`.

## WGSL restrictions

- No custom texture or sampler declarations.
- No `@` attributes, `enable`, `requires`, `override`, atomics, or f16 types.
- No `@builtin` access such as `fragCoord` or `vertex_index`.
- No module-scope `let`; use `const` / `var`.
- Only name-only `#define`, `#ifdef`, `#ifndef`, `#else`, `#endif` are supported.
- No uninitialized output structs or direct construction of output structs.
- Hook parameters are read-only.
- Names beginning with `bloxd` are reserved except documented hook names.
- All WGSL files are concatenated in lexicographic path order into one module.

## Structs, flags, and texture details

- `BloxdSurface.alpha` exists only under `BLOXD_ALPHA`; check all other conditional fields in the Structures page.
- `BloxdFlags` are overlapping independent booleans. Material flags include `opaque`, `emissive`, `vegetation`, `dirt`, `sand`, `rock`; shape/state flags include `slab`, `stairs`, `flat`, `placed`, `held`, `dropped`, `thrown`, `lifeform`.
- Sandstone can be both `sand` and `rock`; Rocky Dirt can be both `dirt` and `rock`.
- `surface.colour` already includes texture × tint × baked AO.
- `textureId == 0` may be a model-owned texture. `bloxdTextureId*` constants identify atlas textures, not player/Mob skins.
- `bloxdTexel` applies the current face's `textureRotation` even when sampling another ID. Read the Texture API page before cross-texture sampling.

## Lighting order

The default Light path applies overlay, shading, enchantment, and world lighting; then adds `surface.emission`; then applies fog. For additive effects, begin with `bloxdDefaultLight`. If rebuilding lighting from `surface.colour`, account for `bloxdShading`, `bloxdWorldLight`, `bloxdLitColour`, emission, and fog exactly once. `fogAlpha` is 0 for no fog and 1 for full fog.

## Pack format and documented limits

Minimal manifest fields:
- `apiVersion`: required JSON number 5.
- `name`: required non-empty string.
- `author`: optional string.
- `description`: optional non-empty string.
- `keepCircleShadows`: optional boolean.

| Item | Limit |
|---|---:|
| WGSL files | 1–256 |
| Total WGSL source | 256 KiB |
| `pack.json` | 64 KiB |
| ZIP archive | 32 MiB |
| ZIP entries | 1,024 |

Include at least one `.wgsl` file. Use valid UTF-8 for every file. Do not use Zip64, split, or encrypted archives. Avoid duplicate paths.

These are local loader / archive limits. Publishing through the in-game Shader Packs catalogue has separate limits: a 512 KB total JSON upload payload, a pack name of 3–32 characters, and a description of at most 300 characters. `validate_pack.py` checks the local folder/ZIP contract; it does not emulate the game's publication payload or catalogue checks.

## Major API limits

No custom textures/samplers, general post-process stage, scene-colour input, general scene-depth input, custom shadow map, true scene-colour SSR/refraction, bloom blur, depth of field, or chromatic aberration. `bloxdOpaqueBehind()` is Liquid-only depth information, not general scene depth. Sky hooks cannot change sun/moon/star geometry or skybox.

## Full source sections to search

Search `references/upstream/ja/00-full.md` for the exact heading or symbol. Especially useful sections: `シェーダーフック`, `入出力構造体`, `関数`, `フラグ`, `バリアントとマクロガード`, `制限と予約名`, `テクスチャAPI`, `ライティング`, `影の表現`, `シェーダーパックにできること・できないこと`, `パフォーマンス`, `実機テストのチェックリスト`, and `コンパイルエラー`.
