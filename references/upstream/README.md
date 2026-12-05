# Bundled Upstream Documentation

This directory contains the generated Japanese documentation snapshot from:

https://github.com/imu31465/Bloxd.io-How-To-Make-Shader-Packs

The source document is generated from upstream Japanese source pages with the upstream `site/scripts/build-full-doc.mjs` script. When upstream carries complete build-time audit bundles, the sync process applies those bundles first (using the same transformations as `site/scripts/build-batched.mjs`) and only then generates the searchable aggregate. The source revision metadata pins the exact source commit and tree. The source Markdown content and its original link targets are preserved by the upstream generator. Because the bundle is a single generated file, page-relative links inside it point to the original upstream page structure; the full content they lead to is also present elsewhere in this aggregate document.

- Language: Japanese
- Source pages represented: 88
- Bundled file: [ja/00-full.md](ja/00-full.md)
- License: CC BY-SA 4.0; see [LICENSE](LICENSE)
- Source revision: see [SOURCE_REVISION.json](SOURCE_REVISION.json)
- Update command: `python scripts/sync_upstream_docs.py` (requires Python 3.12+, Git, and Node.js 22+)

The documentation is unofficial. Its verification labels and caveats are part of the source and should be preserved when interpreting its claims. Engine internals and experimental research are not automatically stable public API contracts.
