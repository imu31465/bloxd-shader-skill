# Lighting Pipeline and Reusable Shader Math

Use this when changing global lighting, shadows, block light, colour grading, material tint, stable random effects, analytic noise, or time-based animation. The corresponding source material is in the `照明` and `数式小技集` sections of the bundled Japanese aggregate.

## 1. Reusable hash and noise building blocks

### Hash without sine

The 2D `pack_hash2` family hashes a floating-point cell without trigonometric precision loss. It is useful for 2D value-noise corners and procedural patterns at large world coordinates. Convert to world coordinates before hashing a world-anchored effect.

### PCG3D for stable texel identity

`pack_hashCell(cell: vec3i) -> vec3f` yields three deterministic pseudo-random channels per integer cell. It suits per-texel sparkle selection, phase, grain, and per-cell variation. To make independent random streams for different effects, hash the same cell with a distinct fixed integer salt/offset for each effect. A different integer input is permuted and avalanched by PCG3D; a very large offset is a defensive way to avoid colliding with nearby real cells and to make the intent obvious, not a requirement for better randomness. Never reuse the same salt for two effects that should vary independently.

For block-atlas texels, a common identity is `floor(position * texelsPerBlock - normal * 0.5) + renderOffset * texelsPerBlock`. The normal bias keeps boundary fragments associated with the texel just inside the face. Evaluate the effect at the texel centre so a whole texel turns on/off together. Hashing camera-relative positions without adding the render offset makes patterns crawl when the camera moves.

### Quintic value noise with analytic slope

For four corner hashes `a,b,c,d`, let `w=f³(f(6f-15)+10)` and `dw=30f²(f(f-2)+1)`. With `k=a-b-c+d`, interpolate `value = a + (b-a)wx + (c-a)wy + k wx wy`; its exact slope is `(dw.x*(b-a+k*wy), dw.y*(c-a+k*wx))`. Return `(value, dx, dz)` as a `vec3f`.

This analytic derivative is useful for water normals and domain warping; it avoids finite-difference samples. When input coordinates are scaled, rotated, or warped, apply the chain rule to the gradient. Use the engine's `bloxdValueNoise2dSlope` when its documented texture period and quantization suit the task; use a custom field when multiple effects need the exact same hash values or a different scale.

## 2. Time that survives the 3600-second wrap

`bloxdSeconds()` wraps at 3600 seconds. A simple sine of raw seconds can visibly jump at that boundary unless its period divides the wrap exactly.

For `pack_hourCycle(cyclesPerHour, offset)`, use `hour = (bloxdSeconds() % 3600) / 3600` and `fract(hour * floor(cyclesPerHour) + offset)`. The `floor` is intentional: it guarantees an integer number of cycles per hour. Use a per-texel random phase so independent texels do not flash in sync. If the effect genuinely requires a non-integer cycle count, choose another time basis or accept and disclose the wrap seam.


## 3. WGSL selection without a ternary operator

WGSL has no `?:` ternary operator. Use `select(falseValue, trueValue, condition)`; the **false value comes first**. The condition is a `bool`, or a matching `vecN<bool>` for component-wise vector selection, and both candidate values must have the same type. There is no multi-way select; chain two-way selections or index an array with an integer.

```wgsl
let lightDirection = select(sunDirection, -sunDirection, moonward);
let positiveStep = select(vec2f(-1.0), vec2f(1.0), delta > vec2f(0.0));
```

Vector selection is useful for per-axis stepping and compact value composition. Do not use it as a safety guard around division, normalization, or another invalid operation: both candidate expressions may be evaluated. Use an explicit `if` before a zero-sensitive calculation.

## 4. Where WGSL floating-point values round

WGSL constant expressions using abstract floating-point literals are evaluated before one final conversion to `f32`; runtime operations on `f32` values round at each operation. Consequently, algebraically equivalent expressions can produce different bit patterns because floating-point operations are not associative.

- Where a value controls a discrete decision (threshold, `step` / `smoothstep` boundary, hash input, or exact comparison), cast constants deliberately with `f32(...)` at the intended boundary so the rounding point is explicit.
- `i32(x)` truncates toward zero. For a negative value that must round down, apply `floor(x)` before converting.
- Keep integer operand types aligned, such as `vec3i * i32`, rather than mixing integer vectors with floating-point scalars.
- Preserve the source expression shape when a recipe explicitly relies on its rounding path; do not algebraically simplify it without checking the visual and numerical consequences.

## 5. Two daylight signals with different jobs

Do not conflate these:

- **`daylight(light)`** derives general world brightness from `skyLightColour` luminance. It follows the actual lighting environment, including custom sky colour and shadowed fragments, and still works when the sun direction is zero. Use it for lighting, grading, and block-light decisions.
- **`dayBySun(sun)`** derives the sun's height in the sky. It is scene-global and appropriate for reflected-sky colour, glint tint, and other effects describing what the sky looks like. In the reference water recipe, worlds without a sun count as day for this signal.

Use fragment `skyLight` / sky openness as a visibility gate where needed. Do not use local shadowed daylight to change the reflected scene itself: two differently shadowed water fragments should still reflect the same sky. A sky signal and a visibility signal are separate inputs.

## 6. Colour measurement and soft clipping

- **BT.709 luminance** (`dot(rgb, vec3f(0.2126,0.7152,0.0722))`) is preferred for modern relative-luminance, saturation, and day/night work.
- **BT.601 luma** (`0.299, 0.587, 0.114`) appears in older video-oriented examples; choose one convention consistently.
- **Peak channel** (`max(r,max(g,b))`) is useful for brightness thresholds and AO-preserving glints.
- To whiten without flattening to pure white, mix the colour toward `vec3f(peak(colour))`. This desaturates while preserving the original peak.
- Soft clipping should scale the entire RGB vector toward a peak knee, preserving channel ratios and hue. A hard `clamp` can flatten bright glints into broad same-colour patches.

Guard luminance and peak denominators with small positive floors. Clamp inputs before fractional powers. A `pow` exponent below one at a zero or negative base can create unstable values.

## 7. Lighting pipeline stages

A well-structured global light pipeline separates:
1. **Lighting analysis:** derive day, shadow reach, block/held light, and composed world light once.
2. **Face shading:** rebuild or tune ambient fill and directional/diffuse response.
3. **Material colour:** apply albedo, material tint, overlays, enchantments, and emission.
4. **Colour grade:** saturation/vibrance, midtone lift, bright-channel desaturation, dark tint, and soft clip.
5. **Spill and fog:** add controlled block-light colour spill; apply the engine fog last.

General day/night should come from `skyLightColour` luminance when worlds may have no sun; use `bloxdSunDirection()` only for effects that genuinely need sun direction or sun height. `bloxdSunDirection()` can be the zero vector. `bloxdShadowDirection()` describes the engine shadow-casting light and is not interchangeable with the sun direction.

`bloxdShadow()` is not necessarily a pure binary visibility term: the documented recipe notes that it can fade with face orientation. If recovering obstruction-only reach by dividing out a face term, protect the denominator and blend to a safe fallback where the face term is weak. Cache the result in the shared per-fragment lighting struct.

The engine composes light inputs using its documented maximum rule, not by simply adding every vector. If a custom lighting pipeline uses additive or multiplicative composition, define the intended physical/visual model and avoid double-counting ambient and sky light.

If replacing the engine's final light colour, start from the appropriate default output structure but deliberately reconstruct the colour path. Preserve albedo/AO, overlay/enchantment, and emission behavior; call `bloxdApplyFog` only once and as the final colour operation. If merely adding a modest effect, prefer modifying the default light result instead of rebuilding the whole pipeline.

## 8. Daylight, shadows, block light, and grading

- **Sunless worlds:** determine daylight from the luminance of `skyLightColour`; a zero sun vector does not mean midnight.
- **Real shadows:** derive the light-facing term from `bloxdShadowDirection()` and the face normal. Treat the raw `bloxdShadow()` value carefully because it may include normal-facing attenuation.
- **Coloured block light:** preserve the RGB nature of `blockLight`. Detect warm/cool light from channel relationships; avoid applying torch tint to neutral/white light. Keep separate reach, warmth, cool-light whitening, and held-light controls.
- **Block-light spill:** in daylight, block light may contribute colour rather than much added brightness. Keep it distinct from actual night/cave illumination; do not describe a colour spill as bloom.
- **Face shading:** apply contrast to the unlit component without crushing emissive faces. Gate outdoor/day tints using sky openness and emission.
- **Grade:** order luminance lift, vibrance, peak-aware bright saturation, dark tint, and soft clipping. Calibrate from the pack's baseline and re-check water/ice highlights after changing the grade.

All constants in `preset_ultra` are reference-pack tuning, not API defaults. Document units and interactions, and re-tune after changing sky colours, water waves, or the global grade.

## 9. Verification checklist

- Day/night remains meaningful when `bloxdSunDirection()` is zero.
- Sun direction and shadow-casting direction are not conflated.
- Texel hashes stay fixed under camera movement and independent channels are actually decorrelated.
- All time cycles cross the 3600-second wrap without jumps.
- Analytic gradients match the field and include coordinate scale/rotation transforms.
- Bright highlights retain hue and AO rather than clipping into broad white patches.
- Lighting, material colour, emission, overlays, grading, and fog are applied in the intended order and only once.
- The final output is tested in all eight variants and visually reviewed in-game.
