# Bloxd Shader Pack API v5 — Working Reference

This is a compact working index for the skill. The full Japanese source documentation is bundled at `references/upstream/ja/00-full.md`; search that local file for the full definitions and recipes. Check upstream before significant version-sensitive work because the game and documentation can change.

Canonical source Markdown on GitHub: [hooks](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/api/hooks.md) · [functions](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/api/functions.md) · [structures](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/api/structures.md) · [variants](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/getting-started/variants.md).

Useful sections in the bundled full document include the Getting Started, API Reference, Guides, Recipes, Troubleshooting, Internals, and History sections. Search the local file by heading or API symbol.

Upstream links for update checks:

- [Hooks](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/hooks/)
- [Functions](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/functions/)
- [Structures](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/structures/)
- [Flags](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/flags/)
- [Lighting](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/lighting/)
- [Texture API](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/texture-api/)
- [Restrictions](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/restrictions/)
- [Variants and guards](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/getting-started/variants/)

## Render targets and hooks

There are ten standard hooks: nine material hooks (three render targets × three stages) plus the Earth-sky hook. Cloud texture baking is an additional optional hook.

| Target | Vertex | Surface | Light |
|---|---|---|---|
| Terrain | `bloxdTerrainVertex(BloxdVertexIn) -> BloxdVertex` | `bloxdTerrainSurface(BloxdSurfaceIn) -> BloxdSurface` | `bloxdTerrainLight(BloxdSurface, BloxdLightIn) -> BloxdLight` |
| Liquid (water) | `bloxdLiquidVertex(BloxdVertexIn) -> BloxdVertex` | `bloxdLiquidSurface(BloxdSurfaceIn) -> BloxdSurface` | `bloxdLiquidLight(BloxdSurface, BloxdLightIn) -> BloxdLight` |
| Model | `bloxdModelVertex(BloxdVertexIn) -> BloxdVertex` | `bloxdModelSurface(BloxdSurfaceIn) -> BloxdSurface` | `bloxdModelLight(BloxdSurface, BloxdLightIn) -> BloxdLight` |
| Earth Sky | — | `bloxdSkyLight(BloxdSkyIn) -> BloxdSky` | — |

Additional hook:

```wgsl
fn bloxdCloudTexture(texel: vec2i) -> f32
```

- Terrain: blocks except water and block models.
- Liquid: water. Terrain hooks do not process water when Liquid hooks are absent.
- Model: block models, items, players, mobs, NPCs, armour, and cosmetics.
- Sky: Earth sky only, not skyboxes or celestial objects.

All hooks are optional. An undefined hook uses the engine default for that stage.

## Eight compile variants

The loader validates every pack against all eight combinations:

- `allow.terrain`, `allow.liquid`, `allow.model`, `allow.sky`
- `strict.terrain`, `strict.liquid`, `strict.model`, `strict.sky`

The preprocessor guards are:

| Guard | Availability | Use |
|---|---|---|
| `#ifndef BLOXD_STRICT` | allow variants | Vertex hooks and any code reachable only from them; also guard `discard` |
| `#ifdef BLOXD_ALPHA` | all Liquid variants and allow Terrain / Model | Access to `BloxdSurface.alpha` |
| `#ifdef BLOXD_SCENE_DEPTH` | all Liquid variants | Calls to `bloxdOpaqueBehind()` |

`BLOXD_LIGHTING` does not exist in v5. Use `bloxdLit()` at runtime.

## WGSL construction rules

- Hook signatures must match the declarations exactly.
- Hook parameters are read-only. Copy an input to a `var` before modifying it.
- Do not construct output structs directly. Start from a default helper, for example:

```wgsl
fn bloxdTerrainSurface(s: BloxdSurfaceIn) -> BloxdSurface {
    var out = bloxdDefaultSurface(s);
    out.colour *= vec3f(1.04, 1.0, 0.96);
    return out;
}
```

- Do not use uninitialized struct variables.
- Identifiers beginning with `bloxd` are reserved except for documented hook names. Prefix custom identifiers with `pack` or `sp`.
- Do not declare textures or samplers yourself.
- Texture sampling helpers (`bloxdTexel`, `bloxdTextureSize`, `bloxdTexelNeighbourhood`) are available only in Surface / Light hooks.
- `bloxdSky(direction)` is available in Surface / Light, not inside the Sky hook.
- `bloxdSetCloudCover(cover)` is available only inside the Sky hook.

## Useful API functions

Verify exact signatures and availability in the current Functions / Lighting docs before use.

| Function | Purpose |
|---|---|
| `bloxdDefaultVertex`, `bloxdDefaultSurface`, `bloxdDefaultLight`, `bloxdDefaultSkyLight` | Start from engine defaults |
| `bloxdLit()` | Runtime lighting-enabled check |
| `bloxdSunDirection()` | Sun direction; may be zero when there is no sun |
| `bloxdShadowDirection()` | Direction of the light casting the engine's shadow |
| `bloxdShadow()` | Engine-provided shadow factor |
| `bloxdAirShadow(t)` / `bloxdAirShadowSteps(offset, count)` | Limited view-ray shadow sampling |
| `bloxdWorldPosition(position)` | Convert render coordinates to world coordinates |
| `bloxdSeconds()` | Elapsed page time for animation, not world clock |
| `bloxdSky(direction)` | Sample sky colour from Surface / Light |

## Noise functions

The current reference lists eight built-in noise functions:

- `bloxdValueNoise2d(p)`
- `bloxdValueNoise2dLattice(point)`
- `bloxdValueNoise3d(p)`
- `bloxdValueNoise2dSlope(p)`
- `bloxdGradientNoise2d(p)`
- `bloxdGradientNoise2dPeriodic(p, period, seed)`
- `bloxdGradientNoise3d(p)`
- `bloxdGradientNoise4d(p)`

Do not assume that a similarly named function has a familiar third-party signature. Read the current Functions page before coding.

## Current manifest and loader limits

Minimal manifest:

```json
{
  "apiVersion": 5,
  "name": "My Pack",
  "author": "Author"
}
```

- `apiVersion`: required JSON number `5`, not string `"5"`.
- `name`: required non-empty string after trimming.
- `author`: optional string.
- `description`: optional non-empty string when provided.
- `keepCircleShadows`: optional boolean.

Current documented limits:

| Item | Limit |
|---|---:|
| WGSL files | 256 |
| Total WGSL source | 256 KB |
| `pack.json` | 64 KB |
| ZIP archive | 32 MB |
| ZIP entries | 1,024 |

Use UTF-8. Do not use Zip64, split or encrypted ZIPs, unsupported compression methods, or duplicate paths. All WGSL files are concatenated into one module in lexicographic path order, so avoid duplicate function / constant declarations across files.

## When uncertain

Do not invent APIs, fields, hook call sites, or capabilities. Search the current API pages or inspect the current engine header and validator research. Clearly separate documented contract, analyzed internals, experiments, and unverified assumptions.