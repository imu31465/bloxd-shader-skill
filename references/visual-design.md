# Visual Design and Quality Bar

This guide translates visual requests into shader behaviour and defines what "looks right" means. A syntactically correct shader that produces the wrong visual result is not complete.

## 1. Turn visual language into observable properties

For each requested effect, define at least three acceptance criteria. Prefer statements that can be judged in a screenshot or repeatable scene:

- Shape: large/small forms, silhouette, edge softness, spacing, and scale.
- Material response: base colour, roughness-like highlight behaviour, transparency, emission, and light response.
- Spatial behaviour: world-anchored, model-local, surface-local, or view-dependent.
- Temporal behaviour: static, periodic, flowing, wind-driven, or reactive.
- Scene coverage: which materials, entities, view angles, and game modes should show it.
- Exclusions: which objects must remain unchanged.
- Failure signs: speckle, camouflage, visible tiling, harsh binary edges, swimming patterns, flicker, clipping, overexposure, double fog, or lost texture detail.

Do not translate adjectives directly into arbitrary constants. First determine which observable property the adjective describes.

## 2. Choose the correct coordinate system

| Coordinate | Use it for | Common failure |
|---|---|---|
| Render position | Short-lived local calculations near the camera | Patterns move or pop as the render origin shifts |
| World position | Terrain-wide patterns, world-space animation, stable waves | Large floating-point coordinates can lose precision |
| Model `localPosition` | Surface patterns attached to a model | It is zero for Terrain and Liquid |
| UV | Detail tied to the sampled texture | Rotations, tiling, and mip changes are ignored |
| Sky direction / screen position | Sky-hook-specific atmospheric effects | Mistaking sky screen pixels for a full-screen post-process input |

Use `bloxdWorldPosition(position)` when the pattern must remain attached to the world. Keep high-frequency calculations in a local coordinate frame where possible. Check continuity at chunk and render-origin boundaries.

## 3. Shape procedural patterns from large to small

A robust procedural material or cloud field normally has:

1. A low-frequency field establishing the main masses and empty regions.
2. A medium-frequency field shaping the boundaries and internal forms.
3. A restrained high-frequency term adding fine detail.
4. Smooth transitions, with thresholds and widths chosen for the target scale.
5. Stable coordinate wrapping and, for animated effects, temporally continuous sampling.

Use domain warping only when it improves the silhouette. Do not stack many unrelated octaves just to make the shader look complicated. A single unlayered hard-threshold noise field often resembles speckles, foam, or camouflage.

Keep noise coordinates, frequencies, and thresholds in named constants. State their approximate world/texture scale in comments. Check the exact built-in noise function signatures in the bundled Functions reference; do not assume a GLSL or library signature. The built-ins have repeat periods (including 256-unit value-noise periods and shorter diagonal simplex periods), so account for those repeats instead of treating them as infinitely non-repeating. Use `bloxdGradientNoise2dPeriodic` for a deliberately tiled 2D field and `bloxdGradientNoise4d` for a seamless time loop when appropriate.

## 4. Clouds: shape first, coverage second

Bloxd exposes a specific cloud-texture path:

- If any cloud-texture accessor is used, define `bloxdCloudTexture(texel: vec2i) -> f32`; the hook is mandatory for those reads and generates the 512×512 baked cloud field.
- The bake value is a signed class mask: values above 0 are one kind of texel; zero and negative values are the other.
- `bloxdCloudTexel`, `bloxdCloudSignedDistance`, and `bloxdCloudSignedDistanceAhead` take integer `vec2i` texel coordinates. The signed-distance helper measures distance to the nearest opposite class in texel units, is capped at ±16, and can return 0 when the engine cannot determine the distance.
- Make the baked field periodic across the full texture extent. Check the repeat period of each noise function; do not assume every noise function naturally tiles at 512. Test both wrap seams.
- The bake runs once per texel outside the normal render pass. Offset later integer texel lookups to move the pattern; do not assume the bake function runs every frame. Fractional movement requires manual interpolation between neighbouring integer samples and is only appropriate if the chosen hook may call those accessors.
- `bloxdSetCloudCover` controls how much sky is covered. It does not, on its own, create a custom cloud silhouette.

Visual acceptance for a natural cloud field:

- A few connected broad masses are visible at the main viewing scale.
- Clear gaps are large enough to read as sky, rather than a uniformly noisy veil.
- Boundaries have soft, varied transitions; no obvious one-pixel or checkerboard cutouts.
- Medium-scale billows support the broad silhouette instead of destroying it.
- Fine detail is restrained and does not turn the field into static or camouflage.
- Movement is continuous, slow enough to read as cloud drift, and does not jump at wrap boundaries.
- Coverage and density changes preserve the large-scale composition.
- The overall result is visibly cloud-like in an in-game screenshot, not merely a noise texture.
- Use a broad region mask, medium billows, and restrained fine detail; use a smooth continuous field for silhouettes and signed-distance samples for internal depth/rim lighting.
- Make `bloxdSetCloudCover(alpha)` track the visible cloud opacity so the native celestial layers are hidden consistently behind dense cloud areas.
- For moving clouds and ground shadows, share exactly one wind-aware world-to-texel mapping between Sky and Light hooks. Intersect the light ray with the cloud-layer plane and preserve some ambient light.
- A planar layer is not volumetric; use multiple independently mapped layers only when the expected visual benefit justifies their extra cost.
- For a block-built thick cloud deck, the underside and side walls must be visually distinct; otherwise the occupancy march collapses into a flat checkerboard plane.
- Keep the horizon dome/fade stable: distant cells should not stretch into rings or flicker as the view approaches the horizon.
- Check X-dominant, Z-dominant, diagonal/corner, and all signed ray directions for DDA traversal consistency; the side face must correspond to the first occupied texel entered through a cell boundary.
- Tune bake coverage, cloud texel size, layer depth, and sky-transmission shares together. These controls are coupled; changing one can alter both silhouette density and apparent thickness.

Cloud bake restrictions matter: do not call texture accessors, derivatives, `discard`, frame-wide uniform functions, or `bloxdWorldPosition` from the bake hook. Use only helpers documented as available there.

## 5. Lighting and material effects

- Preserve `surface.colour` as the baseline. It already contains sampled texture colour, tint, and baked AO.
- Use `BloxdFlags` to isolate the intended material class. Flags can overlap; do not assume `sand`, `rock`, `dirt`, and `vegetation` are mutually exclusive.
- Use `bloxdDefaultSurface` when adjusting material colour/emission/alpha. Preserve enchantment and overlay data unless intentionally changing them.
- For modest highlights or colour grading, start from `bloxdDefaultLight` and add a controlled adjustment.
- For custom lighting, use documented v5 lighting functions and fields. Account for the order of overlay, shading, enchantment, world light, emission, and fog.
- Keep specular response bounded and material-aware. A bright highlight on every block makes the result look wet or metallic even when that is not requested.
- Check zero sun vectors before normalizing. Use `bloxdShadowDirection` for the engine's shadow-casting direction rather than assuming it always equals a valid visible sun vector.
- Avoid adding fog twice. If discarding the default final colour and rebuilding from albedo, explicitly reconstruct fog and emission in the correct order.

## 6. Water and liquid effects

- Water requires Liquid hooks; Terrain hooks do not modify it.
- Use Surface / Light for colour, alpha, absorption, and lighting response. Guard `alpha` with `BLOXD_ALPHA`.
- `bloxdOpaqueBehind()` can estimate depth/thickness only in Liquid variants and only behind `BLOXD_SCENE_DEPTH`.
- This does not provide scene colour. Do not claim true refraction or terrain-to-terrain SSR.
- Use `bloxdSky(direction)` for sky-derived reflections and a restrained Fresnel weight when appropriate; label it as a sky reflection approximation.
- Vertex waves alter geometry and are allow-only. A general-purpose pack must provide a valid strict fallback by guarding the entire Vertex hook path.
- Test top-down, grazing angles, shoreline, underwater view, and night. Water is not validated from one camera angle.

## 7. Models and entity effects

Model hooks also affect items, held objects, dropped/thrown items, players, mobs, NPCs, armour, cosmetics, and block models. Use `flags` to scope the effect before applying it. Use `localPosition` for model-attached patterns. Test first-person held items and player skins separately from placed models; `textureId == 0` can represent model-owned textures.

## 8. Sky and celestial effects

`bloxdSkyLight` changes Earth-sky colour only; it does not run for cube skyboxes. The native sun/moon billboards and star cube have no direct geometry-editing hooks. However, on Earth sky a pack can use `bloxdSetCloudCover` to hide the native celestial layers for selected sky pixels, then paint a replacement shape or star field into the returned sky colour. This supports a diamond/square/disc sun, a painted moon, or a custom star field as a **hide-and-repaint approximation**, not as modification of the native objects. The cover mask affects stars, sun, and moon together. Painted replacements are behind fog while native billboards are drawn above/without that fog, so test the horizon and opacity transitions. Use `sky.sunOpacity` / `moonOpacity` and guard zero sun vectors. See `references/sky-clouds-sun.md` for two source-recipe defects that must be corrected before copying.

## 9. Animation, performance, and iteration

- Use `bloxdSeconds()` for shader animation, not for claims about the world's day/night state.
- Animate coordinates smoothly and keep patterns periodic where needed.
- Avoid time-dependent threshold changes that make edges flicker.
- Start with low sample counts. Profile before adding expensive loops, hash functions, texture samples, derivatives, or repeated trigonometry.
- Use fixed camera positions and consistent scenes for before/after comparisons.
- When visual output is wrong, identify which acceptance criterion failed (shape, scale, edge, lighting, animation, coverage, or performance) and change the responsible part of the algorithm. Do not defend a technically valid but visually incorrect result.
