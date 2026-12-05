# Water and Ice Shader Workflows

Use this with the bundled `水のレシピ`, `氷のレシピ`, `照明` and `数式小技集` sections. The source recipes report eight-variant validator success; that is not proof of current in-game visual quality. Treat their constants as reference-pack calibration, not universal defaults.

## 1. Capability boundary

The pack API cannot sample scene colour or a general scene-depth buffer. Water can create convincing **pseudo-reflection** by reflecting the view vector and sampling a private sky function or `bloxdSky(direction)`. It cannot produce true SSR, scene refraction, or reflections of terrain, players, and objects.

Water geometry displacement belongs to Liquid Vertex and is allow-only. The Ultra-derived water system intentionally avoids that dependency: it creates the moving surface impression through analytic wave heights and a perturbed normal in Surface / Light. This is compatible with strict variants when the whole dependency graph avoids Vertex-only features.

Use Terrain Light for ice. `bloxdTextureIdIce` identifies the translucent ice atlas texture; `bloxdTextureIdIceBrick` is a distinct opaque texture and is intentionally not treated as ice. Do not use `textureId` to identify model textures: most model faces carry texture ID 0.

## 2. Water as a layered analytic surface

The reference system is a chain of reusable fields rather than one scrolling noise texture:

- **W1: value noise with analytic slope.** Hash the four integer cell corners, interpolate with quintic easing, and return `(value, d/dx, d/dz)`. This gives a continuous field and exact first derivatives without finite-difference samples.
- **W2: travelling wave trains.** Sum several sine waves with different headings, frequencies, speeds, and decreasing amplitudes. Warp the domain using a slow noise gradient so crests bend rather than remain parallel. Apply wind advection once; adding it in both the warped and flowing coordinates creates double-speed drift.
- **W3: rough / drift / chop.** Separate low-frequency gust patches, medium drifting foam patterns, and high-frequency ripples. Give each field its own scale, speed, and role.
- **W4: analytic ripple normal.** For a height field `h(x,z)`, the normal is proportional to `(-dh/dx, 1, -dh/dz)`. Combine the wave, drift, and chop slopes with independent weights. Preserve side faces; only perturb the top-facing surface.
- **W5: rings.** Add a small radial slope from a few wandering sources. Use a distance guard before normalizing the radial direction and gate or reduce the work at range.
- **W6: reflected sky approximation.** Reflect `-toEye` around the ripple normal, then sample a deliberately designed private sky gradient. This is cheaper and fully tuneable; `bloxdSky(direction)` instead follows the actual pack Earth-sky colour. Neither is a scene reflection.
- **W7: sun/moon glints.** Use a half-vector lobe on the ripple normal, with a narrow sharp lobe and a broader dim lobe. Select sun or moon contribution only after checking the sun direction is non-zero. Clamp highlight tint height so a high noon sun does not make the entire glint orange.
- **W8: texel-stable sparkles.** Identify the face texel with a normal-biased grid (`floor(position * texelsPerBlock - normal * 0.5)`), add the render offset to obtain world-stable integer coordinates, and hash that identity with PCG3D. Evaluate the specular alignment at the texel centre so the whole texel lights as a unit. A per-texel random share and phase prevent every texel flashing together.
- **W9: foam and crest colour.** Derive whitecaps from a combination of swell, chop, and roughness, not one threshold alone. Derive drift foam from the drift and chop fields. Gate these effects by sky visibility so caves do not retain bright water foam.
- **W10: depth and absorption.** In Liquid Surface, use `bloxdOpaqueBehind()` to estimate thickness where `BLOXD_SCENE_DEPTH` exists. Beer–Lambert absorption `1 - exp(-thickness * coefficient)` blends shallow and deep tints. Keep a conservative fallback depth when scene depth is unavailable. Guard alpha fields with `BLOXD_ALPHA`; in strict mode preserve the engine's opacity floor using `max(customAlpha, surface.alpha)`.
- **W11: shore foam.** Classify the hit behind the water as a bank top or vertical side, estimate the gap to that plane, then shape a fixed-width band with per-texel grain, bubbles, and wave-driven lapping. This is an approximation from the one Liquid-only opaque-behind query, not a general shoreline or scene-geometry API.
- **W12: surface-to-light handoff.** A module-scope `var<private>` can carry a per-fragment struct from Liquid Surface to Liquid Light in the same generated fragment pipeline. It is not persistent storage and does not share values across fragments, draws, or frames.

Keep the wave field, sparkle identity, shore foam, and reflected view direction in clearly defined coordinate spaces. Convert render-relative positions to world positions before hashing or making persistent patterns. Use a single wind direction and time convention across all wave, chop, foam, and sparkle components.

## 3. Derivative and depth rules

`bloxdOpaqueBehind()` is callable only from Surface / Light and only in Liquid variants with `#ifdef BLOXD_SCENE_DEPTH`. It must not leak into Terrain, Model, or unguarded helper call graphs.

For the W11 shore normal, the source reconstructs a screen-space normal from `cross(dpdx(behind.position), dpdy(behind.position))` and uses its absolute components for classification. The validator automatically negates `dpdy` calls, so do not manually negate the returned derivative again. If a signed normal is needed, orient it explicitly against a known reference direction instead of trusting the cross-product sign.

**Derivative ordering is a hard gate.** Compute derivative-dependent quantities in the top-level fragment path before divergent early returns or branches that let helper invocations skip them. The W11 recipe specifically warns that an early return before the `bloxdOpaqueBehind()` / derivative evaluation can corrupt quad-shared derivatives. If `var<private>` carries data to Light, write a complete safe value on every Surface path, including emissive and non-top-face paths, before returning.

Guard `BLOXD_ALPHA` fields independently from `BLOXD_SCENE_DEPTH`. Those macros describe different variant availability. Do not assume that because scene depth is available, alpha is also available in the current program.

## 4. Ice lighting without destroying the material

Build an ice-only Terrain Light branch using the named texture constant, and let every non-ice texture use the normal default path.

There are two valid strategies:
- **Additive sheen/glint:** start with `bloxdDefaultLight` and add a restrained half-vector sheen or a texel-stable sparkle. Multiply by sky visibility and actual shadow reach when appropriate.
- **Reconstructed ice lighting:** deliberately rebuild the directional and ambient terms from `surface.colour` / `light` fields, then apply fog exactly once. This replaces the default ice lighting path and requires a complete review of overlays, enchantments, AO, emission, and fog ordering.

For stable ice glints:
1. Find a world-stable texel identity using the normal-biased grid and `bloxdRenderOffset() * texelsPerBlock`.
2. Hash integer texel coordinates with PCG3D; use independent hashed offsets for extra random channels rather than reusing correlated values.
3. Evaluate the half-vector at the texel centre, not at every fragment.
4. Gate candidates sparsely inside the highlight and give every texel its own integer-cycle period and phase.
5. Gate by sun height, sky light, and shadow visibility. Avoid lighting ceilings or covered ice.

Preserve ambient occlusion. `surface.colour` already contains sampled texture colour, tint, and baked AO. When adding a sparkle, scale its colour by the texel's peak channel and face-light amount so it dims in occluded corners. For bright-ice whitening, mix toward `vec3f(peak(colour))`, not pure white or a hard clamp; this desaturates without creating a white plastic look. If the whitening decision must be stable between day and cave lighting, evaluate its threshold with a copy of `light` whose `skyLight` is set to the intended outdoor reference (usually 1).

Avoid double lighting and double fog. If you discard the engine's default `out.colour` and rebuild from albedo, reapply the required overlay/enchant/emission path and call `bloxdApplyFog` exactly once, last. Never use an ice texture ID branch in Model Light.

## 5. Time, hashes, and reusable math

Use the companion `references/lighting-and-math.md` for PCG3D, quintic value-noise slopes, peak/luma helpers, soft clipping, and wrap-safe timed cycles. In particular, `bloxdSeconds()` wraps at 3600 seconds. For a continuous animation across that boundary, use `pack_hourCycle(cyclesPerHour, offset)` with an integer number of cycles per hour and a per-texel phase; a non-integer cycle count still jumps at the wrap.

## 6. Water / ice acceptance checklist

Before delivery, confirm:
- Water remains visually continuous when the camera moves; wave advection does not double-apply wind.
- Analytic slopes and the resulting normal agree with the wave heights; top-face checks do not alter vertical sides.
- Sparkles stay attached to the same world texels and all texels do not flash in sync.
- Reflected sky is explicitly described as a sky approximation, not SSR or scene reflection.
- Water depth and alpha work in Liquid variants with and without `BLOXD_SCENE_DEPTH` / `BLOXD_ALPHA`; strict alpha never becomes more transparent than the engine baseline.
- Shore foam follows the actual hit surface, fades under deep overhangs, and derivative calls execute before divergent exits.
- Ice effects affect `bloxdTextureIdIce`, not `ice_brick` or model texture ID 0.
- Ice AO remains visible; any reconstructed lighting applies fog exactly once and preserves required emission/overlay behavior.
- The final pack passes all eight target variants and is visually checked in-game. Structural pack validation alone does not establish WGSL or visual correctness.

The source W12 integration excerpt contains a suspicious extra closing brace after its repeated helper block. Treat fenced examples as reference snippets, check brace balance and duplicate declarations when assembling code, and compile the actual merged `pack.wgsl` rather than trusting the snippet label.


## 7. Compose water opacity as an ordered stack

Do not collapse the reference water alpha logic into nested `mix()` calls. The full Liquid Surface path adds five independently controlled contributions in this order:

1. **Depth body:** interpolate `SHALLOW_ALPHA` to `DEEP_ALPHA` using water thickness.
2. **Grazing mix:** apply the uniform grazing-angle opacity term.
3. **Texel glint:** under `SPARKLES`, add `glint.x * TEXEL_GLINT * TEXEL_GLINT_ALPHA` to alpha. `TEXEL_GLINT_ALPHA` controls how much opacity the lit texel contributes; it makes a sparkle read as light sitting on the surface rather than a decal behind it.
4. **Shore foam:** under `BLOXD_SCENE_DEPTH`, combine foam with `max(alpha, foam * FOAM_OPACITY)` so the foam contribution is never translucent.
5. **Strict floor and clamp:** only after adding the glint and taking the foam maximum, preserve the engine's strict minimum (`max(customAlpha, surface.alpha)` in the correct guarded path), then clamp to `[0, 1]`.

The order matters: add the glint term, apply the foam maximum, and only then apply the strict floor and final clamp. Each feature should contribute one explicit term so its switch can be disabled without changing the others. Guard `BLOXD_ALPHA` and `BLOXD_SCENE_DEPTH` according to the actual conditional field / Liquid-only API contract; never call `bloxdOpaqueBehind()` from Terrain or an unguarded variant.

The upstream reference constants `TEXEL_GLINT_SHARE / TEXEL_GLINT_FOCUS / TEXEL_GLINT_ALPHA` are `0.3 / 450 / 0.6`, with suggested respective ranges `0.15–0.5 / 300–700 / 0.3–0.8`. They are calibration values, not API defaults.

## 8. Keep celestial height separate from fragment daylight

For water and other reflected-sky effects, use the signal that matches the question. `daylight(light)` derives world illumination from `skyLightColour` and changes with a fragment's local lighting; use it for material lighting and grading. `dayBySun(sun)` describes the sun's height in the sky; use it for the reflected sky, glint tint, crest glow, and foam colour so a shadowed pool does not reflect a different sky from a sunlit pool. Gate visibility with `skyLight` / sky openness separately. The reference `dayBySun` treats a world with no sun as day; always check the sun vector before normalization.
