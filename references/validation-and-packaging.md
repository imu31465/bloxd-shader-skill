# Implementation, Validation, and Packaging Workflow

Read alongside:

- [Current upstream revision and publication sync note](upstream-sync.md)
- [Pack structure source](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/getting-started/pack-structure.md)
- [Validation source](https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs/blob/main/ja/getting-started/validation.md)

- [Quick start](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/getting-started/quick-start/)
- [Pack structure](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/getting-started/pack-structure/)
- [Validation](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/getting-started/validation/)
- [Distribution](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/getting-started/distribution/)
- [Troubleshooting](https://imu31465.github.io/Bloxd.io-How-To-Make-Shader-Packs/ja/troubleshooting/)

## Before implementation

- Inspect the existing manifest and all WGSL files.
- Identify the desired effect, affected render targets, and whether strict compatibility is required.
- Separate what the API documents from engine-internal research and from untested ideas.
- Choose a minimal hook set. Unneeded hooks should usually remain undefined so the engine default is preserved.
- Check the call-site restrictions for every helper used by a hook.
- Plan for all eight variants before writing conditional code.

## During implementation

- Preserve original functionality unless the request explicitly replaces it.
- Use helpers with a pack-specific prefix; never collide with engine-reserved names.
- Keep the default engine path as the baseline wherever possible.
- Handle conditional fields only within their correct preprocessor guards.
- Avoid expensive nested loops and excessive noise samples. Start with a small number of samples, then add detail only when visual evidence justifies it.
- Avoid discontinuities at world-coordinate or texture-wrap boundaries.
- Split files by concern when it improves maintainability; the loader itself reads every `.wgsl` in the ZIP and combines them in lexicographic path order as one module. No specific entry filename is required, and `#define` flags are collected pack-wide before conditionals are evaluated.

## Validation layers

A complete validation requires more than reading the code:

1. **Loader checks** — archive layout, manifest, encoding, and size limits.
2. **Static validation** — syntax, types, reserved identifiers, hook signatures, conditional fields, strict policy, and all eight variants.
3. **Browser WebGPU compilation** — the real browser compiler can reject code that a static analyzer accepted.
4. **In-game visual test** — inspect the target scene, camera positions, relevant blocks / models / water / sky, and performance.

The in-game sequence documented by the upstream guide is:

1. Load the folder or ZIP from Settings → Shader Pack.
2. Read any validation errors shown by the loader.
3. Reload the page; selection alone may not activate the new pack.
4. Confirm the ready status after reload.
5. Test an allow game and a strict game where relevant. Most games are strict; general-purpose packs must not rely on vertex movement or `discard`.
6. Re-test after relevant game updates because saved packs can be revalidated against changed engine headers or texture definitions.

Do not describe a pack as "tested" or "verified" unless the actual relevant validation step was performed. Use precise status wording such as "static review passed; in-game compilation not run."

## Minimal manifest fields

The only required `pack.json` fields are `apiVersion` (JSON number `5`) and `name` (a non-empty string); `author`, `description`, and `keepCircleShadows` are optional. Omit optional fields when their defaults are the desired behavior.

## Packaging checklist

- [ ] Exactly one `pack.json` at the ZIP root plus one or more `.wgsl` files
- [ ] `apiVersion` is numeric `5`
- [ ] `name` is a non-empty string
- [ ] Include 1–256 needed `.wgsl` files and required assets (custom textures are not supported by the shader API)
- [ ] Files are valid UTF-8
- [ ] No duplicate ZIP paths
- [ ] At least one `.wgsl` file; at most 256
- [ ] Total WGSL source: at most 256 KB
- [ ] Manifest: at most 64 KB
- [ ] ZIP: at most 32 MB and 1,024 entries
- [ ] ZIP is not Zip64, split, or encrypted; use a supported compression method
- [ ] All eight variants are accounted for
- [ ] Browser WebGPU validation and in-game visual checks are clearly reported

## Separate limits for in-game catalogue publishing

The local loader limits above are not the same as the in-game Shader Packs catalogue upload limits. The current upstream distribution guide lists a maximum 512 KB JSON payload for the complete uploaded pack, a pack name of 3–32 characters, and a description of at most 300 characters. A ZIP can satisfy the 32 MB local loader limit and still be too large for catalogue publication. The bundled `validate_pack.py` checks folder/ZIP packaging rules; it does not construct or validate the game's JSON publication payload, name/description limits, account eligibility, or generated catalogue screenshots.

## Report format

When delivering a pack, state:

- The exact files created or changed
- The purpose of each hook / file
- The implemented visual behavior
- API constraints or compromises
- What was statically reviewed
- Whether browser compilation and in-game tests were actually run
- Any remaining issue, with reproduction context if known