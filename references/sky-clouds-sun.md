# Earth Sky, Celestial Replacements, and Realistic Clouds

Use this guide with `references/api-v5.md`, `references/visual-design.md`, and the `空・太陽・月のレシピ`, `雲のレシピ`, and `太陽と月` sections in `references/upstream/ja/00-full.md`. The Japanese snapshot is pinned in `references/upstream/SOURCE_REVISION.json`.

## 1. Earth-sky hook and render order

The Sky hook is:

```wgsl
fn bloxdSkyLight(sky: BloxdSkyIn) -> BloxdSky {
    var out = bloxdDefaultSkyLight(sky);
    // Adjust out.colour deliberately.
    return out;
}
```

It changes Earth-sky colour only. It does not run for cube-textured skyboxes (`gloomy`, `interstellar`, `space_*`). `bloxdDefaultSkyLight` preserves the game's atmospheric baseline (luminance, turbidity, Rayleigh scattering, tint, and the small sun feature embedded in the sky colour). Starting from a blank colour discards that baseline.

The important composition distinction is:

1. The Sky hook returns the Earth-sky colour.
2. The engine composites fog over that colour.
3. The native star field is drawn, followed by native sun and moon billboards.

`BloxdSkyIn.sunOpacity`, `moonOpacity`, and `starOpacity` describe those later native layers. They are inputs, not writable geometry fields. `bloxdSky(direction)` samples sky colour from Surface / Light hooks; it does not include the later fog pass or native celestial billboards.

## 2. Native celestial objects: direct editing versus hide-and-repaint

There are no direct shader-pack hooks for editing the native sun/moon billboard geometry, the star cube, or a cube skybox. Do not claim that a pack changes the actual native mesh or texture.

However, the Earth-sky hook and `bloxdSetCloudCover` support a useful **hide-and-repaint approximation**:

- Compute the angular offset of the current `sky.direction` from the sun or moon direction.
- Call `bloxdSetCloudCover` with a mask that covers the native billboard in that region.
- Paint a replacement shape into `out.colour` at the same direction.
- Multiply the replacement's opacity by the corresponding `sky.sunOpacity` or `sky.moonOpacity`.

This can create a diamond, square, disc, four-point star, glow, crescent moon, or custom star field. It is not direct geometry editing: the replacement is painted into Earth-sky colour, so it is affected by the later fog pass. Native billboards are drawn above/without that fog. Test the horizon carefully.

`bloxdSetCloudCover(cover)` is a shared per-pixel mask for stars, sun, and moon. It is not an individual celestial visibility API. A cover of 1 hides all native celestial layers at that sky pixel; a cover of 0 leaves them visible; partial cover reduces all of them together. The last call in the Sky hook wins. A star-field replacement commonly uses cover 1 and draws its own stars into `out.colour`.

When painting a replacement:
- Start from `bloxdDefaultSkyLight(sky)` unless intentionally replacing the entire atmosphere.
- Use a stable orthonormal basis perpendicular to the celestial direction and angular coordinates derived from `dot(sky.direction, right/up)`.
- Keep raw angular coordinates distinct from coordinates normalized by the desired half-width. A cover helper that expects radians must not be passed already-normalized coordinates.
- Follow `sky.sunOpacity` / `sky.moonOpacity`; do not infer visibility from sun height alone.
- Check `length(bloxdSunDirection())` before normalizing. The moon direction is `-bloxdSunDirection()` only if the sun vector is non-zero. A zero vector does not reveal the moon direction.
- Guard horizontal direction projections before normalizing; they can be zero when looking exactly up/down.
- Do not use `select(0.0, value / length, length > 0.0)` as a divide-by-zero guard. WGSL may evaluate both value expressions. Use an explicit `if`.

### Known defects to correct before borrowing the bundled sky recipe

The upstream `recipes/sky.md` S5 moon example (included in the bundle’s `空・太陽・月のレシピ` section) computes `u` and `v` already divided by `packMoonHalfWidth`, then passes them to `pack_hideMoonCover`, which divides by `packMoonHalfWidth` again. This makes the native-moon cover region far too small. Keep two coordinate pairs instead:

```wgsl
let uRaw = dot(sky.direction, right);
let vRaw = dot(sky.direction, trueUp);
bloxdSetCloudCover(pack_hideMoonCover(uRaw, vRaw));

let u = uRaw / packMoonHalfWidth;
let v = vRaw / packMoonHalfWidth;
// Use normalized u/v for the custom moon mask.
```

The S2 sun example's cover helper expects raw angular offsets; preserve that contract. Do not mix raw angular units, half-width-normalized units, degrees, and radians in one helper.

## 3. Cloud texture: bake, accessors, and signed distance

The engine exposes:

```wgsl
const bloxdCloudTextureSize: i32 = 512;

fn bloxdCloudTexture(texel: vec2i) -> f32 {
    // Return a deterministic, periodic scalar for this texel.
    return 0.0;
}
```

The bake runs once per texel (262,144 values) outside the ordinary render pass. The bake hook is required if the pack calls any of `bloxdCloudTexel`, `bloxdCloudSignedDistance`, or `bloxdCloudSignedDistanceAhead`. Values above zero are one class (commonly cloud); zero and negative values are the other class.

The accessors use integer `vec2i` coordinates and wrap across the 512×512 field:
- `bloxdCloudTexel(texel)` reads the baked scalar.
- `bloxdCloudSignedDistance(texel)` measures the nearest opposite class in texel units, negative for the positive-valued class and positive for the other class. It is capped at ±16; zero may also mean that the engine could not determine a distance.
- `bloxdCloudSignedDistanceAhead(texel, direction)` measures in one direction and can skip up to `abs(r)-1` texels when marching in that direction.

Bake restrictions:
- Documented built-in noise functions are available.
- Texture accessors, derivatives, `discard`, frame-wide functions such as `bloxdSeconds` / `bloxdEyePosition`, and `bloxdWorldPosition` are unavailable.
- Do not assume other helpers are available unless the current hook reference explicitly permits them.

The field must tile over the full 512×512 period. Account for the built-in repeat period of each noise function; closing the outer edge does not remove internal repetition. Use explicitly periodic gradient noise for larger structures and verify both axes at the actual sampling scale. The bake is static after pack load/code change. Animate by offsetting later lookups. Fractional movement requires interpolation between integer samples and is valid only in hooks allowed to call the cloud accessors.

## 4. Building clouds that read as clouds

Treat the cloud field as a coherent shape system, not a single noise threshold:

1. A low-frequency region mask creates a few large cloud masses and broad clear gaps.
2. A medium-frequency field creates rounded billows and varied boundaries.
3. A restrained high-frequency field supplies edge detail without turning the image into static.
4. Smooth continuous evaluation controls alpha at the silhouette; the baked signed-distance field adds interior depth, silver linings, and soft underside shading.
5. Use sun direction for directional edge lighting. Preserve a blue-grey underside and avoid uniformly bright white clouds.
6. Tie `bloxdSetCloudCover(alpha)` to the visible cloud opacity so native sun/moon/stars are occluded consistently behind clouds.

A useful documented starting point is the upstream C2 multi-scale cumulus recipe: region noise at `p*0.5`, puff noise at `p`, detail at `p*2`, with periodic periods chosen to tile 512. Cirrus can use anisotropic noise and lower alpha. The C4 lighting recipe uses signed-distance depth, a sun-facing sample, a silver rim, and a blue-grey underside.

## 5. Moving clouds and matching ground shadows

Because the bake is static, move the lookup coordinates, not the bake. For wind vector `wind`, evaluate the field at `worldXZ - wind * bloxdSeconds()`. This makes the cloud pattern appear to move in the wind direction.

Use a single shared world-to-texel mapping helper for:
- the cloud texture/SDF lookup used by `bloxdSkyLight`;
- the same moving cloud lookup used by Terrain / Model Light to calculate ground shadows.

For a planar cloud layer, intersect the ground fragment's ray toward the light with the cloud height plane, map that world XZ hit through the same wind-offset helper, and sample the baked field. Keep an ambient-light floor instead of making cloud shadows fully black. A single plane is not volumetric; stacking separately mapped layers can approximate depth/parallax.

### Known coordinate mismatch in the current upstream C2/C5 examples

Audit the mapping before copying it. The bake maps `texel` to noise coordinates as:

```wgsl
let p = vec2f(texel) / vec2f(f32(bloxdCloudTextureSize)) * 16.0;
// p = texel / 32.0 because bloxdCloudTextureSize is 512.
```

The sample's integer mapping is `texel = worldXZ / packCloudScale`. Therefore the corresponding continuous world-to-noise mapping is:

```wgsl
fn pack_cloudCoords(worldXZ: vec2f) -> vec2f {
    return worldXZ / vec2f(packCloudScale * 32.0);
}
```

The current upstream C2/C5 text instead divides by `packCloudScale * 16.0`, which is twice the frequency of the baked texture/SDF mapping. That can make the smooth coverage field and the baked mask/edge shading disagree. Either correct the continuous mapping as above or change the bake and integer lookup mapping together. Keep the 512-texel world period and both wrap seams consistent.

## 6. Block-built clouds: thick-layer ray marching

The new upstream C7 recipe is a different rendering style from the continuous flat cloud layers in C1-C6. It treats the 512×512 baked mask as a horizontal occupancy map and extrudes that map through a finite vertical depth. A sky ray enters the layer at `bottom`, exits at `top`, and traverses the 2D texel grid. This creates obvious block-shaped cloud cells, a visible underside, darker sides, and a thick deck rather than a smooth flat sheet.

Core components:
- **Coverage-calibrated bake:** combine coarse and fine periodic noise, then apply a fixed affine remap before subtracting the chosen threshold. The constants are coupled to the noise scale and texel size; changing cloud size, period, or threshold requires recalibrating the expected coverage.
- **Thick layer projection:** map the ray to bottom and top intersections at `cloudHeight` and `cloudHeight + cloudDepth`, converted to texel coordinates. A dome term such as `direction.xz / (direction.y + dome)` bounds the horizon slope so distant blocks do not stretch into a thin unstable ring. Add a horizon fade.
- **2D DDA traversal:** compute the parametric time to the next X and Z texel boundaries (`next.x`, `next.y`); visit whichever boundary is reached first, then increment that axis's next-boundary time. Repeat until the ray exits the layer. Positive and negative direction components need separate boundary distances.
- **Distance-ahead acceleration:** `bloxdCloudSignedDistanceAhead(texel, delta)` can skip the next `abs(r)-1` same-class texels. A negative result means the current ray starts inside the positive/cloud class; zero means the engine could not determine the distance, so fall back to a direct texel walk. Treat returned distance and march direction consistently.
- **Bottom versus side shading:** the first occupied texel at the start of the ray is the underside; an occupied texel entered through an X/Z boundary is a side. Give them separate sky-transmission shares (`skyInClouds` versus `skyInSides`) to make the block structure visible.

Important source-review warning: the published C7 prose explicitly says the DDA comparison must use the *current, updated* `next` boundary times after every step. Keep the comparison and the per-axis increment in the same loop iteration; do not accidentally reuse stale crossing times or advance the wrong axis. Test rays dominated by X, by Z, exact/near corner crossings, and all four sign combinations.

C7's layer height is a world-space plane in the sample, despite its comment calling it "above the camera"; inspect the actual camera Y and world placement in your implementation. A single extruded occupancy map is a blocky thick cloud deck, not a full volumetric simulation with internal density, multiple scattering, or physically based lighting.

### Continuous-field mapping warning update

The continuous mapping mismatch previously identified in C2/C5 is also repeated by the combined C6 sample: if the bake maps `p = texel * (16/512)` and integer sampling maps `texel = worldXZ / scale`, then the matching continuous coordinate is `worldXZ / (scale*32)`. The published C2/C5/C6 examples use `scale*16` in the continuous path, twice the baked frequency. Fix both paths consistently before using signed-distance shading, smooth coverage, and ground shadows together.

## 7. Verification boundary

The upstream recipe status says its examples passed an eight-variant WGSL validator and an offline WebGPU render check, but explicitly says in-game testing was not performed. Treat this as source-reported verification, not proof that the current live game build accepts or visually renders every example.

For every delivered sky/cloud pack:
- Re-check signatures and hook reachability against the current API pages.
- Guard zero-length vectors and all divisions explicitly.
- Check the bake, continuous field, SDF lookup, Sky coverage, and ground-shadow transforms use the same coordinate system.
- Test the full 512×512 wrap in both axes and at multiple animation times.
- Compile all eight variants in the target environment when available.
- Capture actual in-game screenshots at the intended camera scale; a noise preview or offline render alone does not establish natural-looking clouds.
