# Earth Sky, Clouds, and Celestial Objects

This note exists to prevent a common category error: changing the Earth-sky colour is not the same as changing the sun, moon, stars, or skybox. The full source explanation and related WGSL examples are bundled in `references/upstream/ja/00-full.md`; search for `Sky フック`, `雲テクスチャフック`, `太陽と月の正体`, or `できること・できないこと`.

Canonical source Markdown: [hooks](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/api/hooks.md) · [functions](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/api/functions.md) · [structures](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/api/structures.md) · [constraints](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/guides/constraints.md).

Read alongside:

- [Sky / cloud hooks](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/hooks/)
- [Functions: sky, cloud, and noise](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/functions/)
- [Sky input/output structures](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/api/structures/)
- [What the API can and cannot do](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/guides/constraints/)
- [Sun and moon internals](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/internals/sun-and-moon/)

## What the Sky hook controls

The current Sky hook is:

```wgsl
fn bloxdSkyLight(sky: BloxdSkyIn) -> BloxdSky {
    var out = bloxdDefaultSkyLight(sky);
    // Modify out.colour here.
    return out;
}
```

It controls the colour of the **Earth sky**. The default helper is a good baseline because it preserves the game's sky settings, including luminance, turbidity, Rayleigh scattering, and tint.

`BloxdSkyIn` includes the sky direction / position, screen position, sky settings, fog information, celestial opacities, and lighting colours. Treat its fields as inputs; the opacity fields do not provide writable controls over celestial geometry.

## What it does not control

The engine draws additional elements after the Sky hook. The documented order is fog, stars, then sun and moon.

The following are outside the documented Sky hook's control:

- Skybox geometry / style (for example, gloomy or space skyboxes)
- The actual sun disc's shape, size, texture, or geometry
- Moon geometry
- Star geometry

Therefore, do not claim that an ordinary shader pack can turn the sun disc into a diamond, replace it with a custom sprite, stretch it, or directly edit its outline. The documented API does not provide a hook for those objects.

The `sunOpacity`, `moonOpacity`, and `starOpacity` inputs describe the elements that will be composited after the hook. They are not output settings.

## Cloud coverage

From `bloxdSkyLight`, call:

```wgsl
bloxdSetCloudCover(cover);
```

The value is a coverage fraction from 0 (clear) to 1 (fully covered). The last call wins. Celestial objects are shown only in the uncovered part of the sky.

This changes cloud coverage, not the shape of the sun disc. Do not use cloud coverage as a claim of custom celestial rendering.

## Custom cloud texture

When using the cloud-texture accessors, define the optional bake hook:

```wgsl
fn bloxdCloudTexture(texel: vec2i) -> f32 {
    // Return the value for this texel.
    return 0.0;
}
```

The engine bakes a 512×512 texture once per texel outside the normal render pass. The API exposes:

- `bloxdCloudTexel(texel)` — read a baked texel value
- `bloxdCloudSignedDistance(texel)` — signed distance to the nearest texel of the other kind
- `bloxdCloudSignedDistanceAhead(texel, direction)` — directional / ahead-only distance information

The bake function must repeat over the 512-texel period for seamless wrapping. For movement, offset the lookup coordinates rather than assuming the baked texture is recalculated every frame.

### Bake-hook restrictions

Inside `bloxdCloudTexture`:

- Built-in noise functions are available.
- Texture accessors such as `bloxdTexel` are not available.
- Derivatives are not available.
- `discard` is not available.
- Frame-wide uniform helper functions such as `bloxdEyePosition` are not available.
- `bloxdWorldPosition` is not available.

Read the current hook reference before relying on any other helper.

## Visual quality guidance for clouds

A convincing cloud field needs structure at multiple scales:

1. Establish broad cloud masses and clear gaps at a low spatial frequency.
2. Shape the mass boundaries with a smooth density transition rather than a hard binary threshold.
3. Add smaller billows and restrained high-frequency detail without destroying the large-scale structure.
4. Keep the field tileable at the 512×512 boundary.
5. Animate by moving sample coordinates smoothly; avoid flickering or abrupt phase changes.
6. Use lighting and colour variation to give cloud masses volume, while respecting the hook's available inputs and the actual engine compositing path.

A single unlayered noise threshold usually looks like speckle, foam, or camouflage rather than clouds. If the available hook does not expose a required render input, approximate the look honestly instead of inventing access to depth, scene colour, or celestial geometry.

## Sun direction is not sun geometry

`bloxdSunDirection()` is useful for lighting and directional effects. It may return the zero vector when no sun is present, so test its length before normalizing it.

The moon is documented as opposite the sun direction. Do not assume a world has a moving day/night cycle: the default world can use a static sun direction, and `bloxdSeconds()` is elapsed page time, not the world clock.

For engine shadow direction, use `bloxdShadowDirection()` rather than assuming that the visible sun direction is always the shadow-casting light direction.