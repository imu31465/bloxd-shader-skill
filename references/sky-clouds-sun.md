# Earth Sky, Clouds, and Celestial Objects

Read this note with `references/api-v5.md` and the corresponding Sky, Functions, Structures, and Constraints sections in `references/upstream/ja/00-full.md`.

## Sky hook

    fn bloxdSkyLight(sky: BloxdSkyIn) -> BloxdSky {
        var out = bloxdDefaultSkyLight(sky);
        // Adjust out.colour deliberately.
        return out;
    }

This hook controls the colour of the Earth sky. The default helper preserves the game's sky settings, including luminance, turbidity, Rayleigh scattering, and tint.

The hook does not control skybox geometry, the actual sun disc, moon geometry, or star geometry. The engine composites fog, stars, then sun and moon after the Sky hook. `sunOpacity`, `moonOpacity`, and `starOpacity` in `BloxdSkyIn` are inputs describing later composition; they are not writable shape/texture controls.

Therefore a normal shader pack cannot make the sun disc diamond-shaped, resize or stretch it, replace it with a sprite, or directly edit its outline. Do not describe cloud coverage, a screen-space colour patch, or a sky gradient as a true sun replacement.

## Cloud coverage

Inside `bloxdSkyLight`, call `bloxdSetCloudCover(cover)` to set coverage from 0 (clear) to 1 (fully covered). The last call wins. Celestial objects are drawn only in the remaining clear regions. This is a coverage control, not the cloud shape generator.

## Custom cloud texture

The bake hook is optional for packs that do not read the custom cloud field. If the pack uses any of `bloxdCloudTexel`, `bloxdCloudSignedDistance`, or `bloxdCloudSignedDistanceAhead`, defining `bloxdCloudTexture` is mandatory. Define the bake hook as follows:

    fn bloxdCloudTexture(texel: vec2i) -> f32 {
        // Generate a deterministic periodic field for this texel.
        return 0.0;
    }

The engine bakes a 512×512 field once per texel outside the normal render pass. Built-in noise functions are available there, but frame-wide functions and world-position conversion are not. Choose noise scales with their built-in repeat periods in mind; use an explicitly periodic function when the desired bake period is known. The current API also exposes `bloxdCloudTextureSize`, `bloxdCloudTexel`, `bloxdCloudSignedDistance`, and `bloxdCloudSignedDistanceAhead`. Verify their exact signatures and semantics in the bundled Functions page before use.

The field must repeat seamlessly over the full texture size. The hook returns one scalar per texel; values above 0 are one class and values at or below 0 are the other. `bloxdCloudTexel`, `bloxdCloudSignedDistance`, and `bloxdCloudSignedDistanceAhead` read it with integer `vec2i` coordinates. The signed distance is measured in texels, negative on the positive-valued class, and capped at ±16; 0 can also mean that the engine could not determine a distance. Animate by offsetting later lookup coordinates; the baked field is not assumed to regenerate every frame. Since the read API is integer-addressed, sub-texel motion requires explicit interpolation between nearby texel samples and must only be attempted in a hook where the accessors are permitted. Avoid a discontinuity at either axis boundary.

### Bake-hook restrictions

Inside `bloxdCloudTexture`:

- Built-in noise functions are available when their signatures are documented.
- Texture accessors such as `bloxdTexel` are unavailable.
- Derivatives are unavailable.
- `discard` is unavailable.
- Frame-wide uniform functions such as `bloxdEyePosition` are unavailable.
- `bloxdWorldPosition` is unavailable.
- Do not assume any other helper can be called unless the current hook reference explicitly permits it.

## Cloud quality

A convincing field starts with coherent large-scale masses and clear gaps. Use secondary scales to shape boundaries and billows, then restrained fine detail. Smooth transitions rather than a single harsh threshold. Make density and coverage controls predictable. Animate lookup coordinates smoothly, not the bake itself. Test both wrap axes and several time offsets.

A single unlayered noise threshold often looks like speckles, foam, or camouflage instead of clouds. Treat the sign of the bake value as the class mask and use the signed-distance result only within its ±16-texel range. Check each noise function period against the 512-texel bake period; a function with a shorter built-in period may visibly tile even when the texture seam closes. Evaluate a rendered in-game view at the intended camera scale; a pretty scalar texture preview is not sufficient evidence that the cloud renderer will display natural clouds.

## Sky sampling from materials

`bloxdSky(direction)` can sample the sky colour from Surface / Light hooks. It does not expose the full scene colour and does not grant control over celestial geometry. Check its call-site restrictions and current behaviour for Earth sky versus skyboxes in the bundled Functions reference.

## Sun and time

`bloxdSunDirection()` may return a zero vector when the sun is absent. Check its length before normalization. `bloxdShadowDirection()` is the direction of the light casting engine shadows and should not be blindly treated as identical to the visible sun direction. `bloxdSeconds()` is elapsed page time, not the world's day/night clock; a default world may have a static sun.
