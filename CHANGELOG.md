# Changelog

## 1.1.0 — Visual quality and agent execution upgrade

- Expanded the skill into a complete end-to-end workflow with explicit inspection, planning, implementation, validation, visual iteration, and delivery gates.
- Added visual acceptance criteria and guidance for procedural shape design, realistic clouds, lighting, water, models, animation, and screenshot-based review.
- Clarified documentation precedence and warned against copying stale v4-era guide snippets into API v5 shaders.
- Expanded API v5 guidance for WGSL restrictions, overlapping material flags, texture ID/rotation semantics, lighting order, safe vector math, and strict/allow compatibility.
- Added a pack folder/ZIP validator for manifest, archive layout, UTF-8, and documented size limits; explicitly states it is not a WGSL compiler.
- Updated upstream snapshot audit metadata after confirming the bundled Japanese aggregate matches the current upstream Japanese aggregate.


## 1.0.0 — Initial distributable release

- Added the Bloxd.io WebGPU shader-pack Agent Skill for API v5.
- Bundled the full Japanese shader-pack documentation snapshot for offline reference.
- Added upstream documentation synchronization through reviewable weekly PRs.
- Added structural validation and reproducible package generation.
- Added GitHub Release automation for both `.zip` and `.skill` assets, including SHA-256 checksums.
