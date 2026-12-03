// Minimal API v5 example.
// The engine prepends its API header when the pack is loaded.

const packWarmth: f32 = 0.18;

fn bloxdTerrainSurface(surface: BloxdSurfaceIn) -> BloxdSurface {
    var out = bloxdDefaultSurface(surface);
    let warmTint = vec3f(1.06, 1.0, 0.92);
    out.colour = clamp(
        out.colour * mix(vec3f(1.0), warmTint, packWarmth),
        vec3f(0.0),
        vec3f(1.0)
    );
    return out;
}
