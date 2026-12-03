# Upstream Documentation Sync

Last checked: 2026-12-04 (Asia/Seoul)

## Source revision inspected

Repository: https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs  
Branch: `main`  
Tree / commit at inspection: `10024038e99d5740f28108fff3ffd1a30c04854d`

The source commit was pushed on 2026-12-03 and its message records the current-spec refresh across the language editions. The Japanese files used for this skill included:

- `ja/README.md`
- `ja/api/hooks.md`
- `ja/api/functions.md`
- `ja/api/structures.md`
- `ja/api/pack-format.md`
- `ja/api/restrictions.md`
- `ja/getting-started/hooks.md`
- `ja/getting-started/variants.md`
- `ja/getting-started/validation.md`
- `ja/getting-started/pack-structure.md`
- `ja/guides/constraints.md`
- `ja/internals/sun-and-moon.md`

## Facts verified in that source revision

- Shader-pack API: v5.
- Ten standard hooks: nine Terrain / Liquid / Model hooks plus `bloxdSkyLight`.
- `bloxdCloudTexture` is an additional optional bake hook; it is not counted among those ten standard hooks.
- The loader checks eight variants: strict / allow × terrain / liquid / model / sky.
- Cloud texture size: 512 × 512.
- Eight built-in noise functions are documented.
- The texture catalog count is 1,018.
- The pack input uniform is documented as 80 bytes with six slots.

## Publication / index mismatch observed

During this check, some search-indexed summaries of the published documentation still reported older values, including 9 hooks, 6 variants, and 1,017 texture names. The inspected GitHub `main` source files contained the newer values above.

This may reflect indexing or publication lag; it is not proof that every page on the live website is stale. When a page, search snippet, and source file disagree:

1. Inspect the current `main` Markdown file directly.
2. Compare the relevant API and validation pages, not only the landing-page summary.
3. Check whether the website has deployed that source revision.
4. Do not silently mix counts or API contracts from different revisions.
5. Record the exact source revision used for any significant implementation.

This note is a creation-time snapshot, not a permanent assertion that API v5 will remain current. Re-check upstream before future work.
