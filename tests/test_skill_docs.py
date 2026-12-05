"""Regression checks for current sky/cloud recipe integration."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_skill  # noqa: E402


class SkillDocsIntegrationTests(unittest.TestCase):
    def test_snapshot_records_current_source_page_count(self) -> None:
        metadata = json.loads(
            (ROOT / "references/upstream/SOURCE_REVISION.json").read_text(encoding="utf-8")
        )
        self.assertEqual(metadata["source_page_count"], 88)
        self.assertEqual(validate_skill.validate_upstream_snapshot(ROOT), [])

    def test_bundled_manual_contains_the_new_sky_and_cloud_recipes(self) -> None:
        manual = (ROOT / "references/upstream/ja/00-full.md").read_text(encoding="utf-8")
        self.assertIn("## 雲のレシピ", manual)
        self.assertIn("## 空・太陽・月のレシピ", manual)
        self.assertIn("bloxdCloudTextureSize", manual)
        self.assertIn("bloxdSetCloudCover", manual)

    def test_bundled_manual_contains_water_ice_architecture_and_block_cloud_recipes(self) -> None:
        manual = (ROOT / "references/upstream/ja/00-full.md").read_text(encoding="utf-8")
        self.assertIn("# 水のレシピ", manual)
        self.assertIn("# 氷のレシピ", manual)
        self.assertIn("# パックの設計", manual)
        self.assertIn("## C7. ブロックで組んだ雲", manual)
        self.assertIn("bloxdCloudSignedDistanceAhead", manual)
        self.assertIn("pack_hourCycle", manual)

    def test_new_task_guides_cover_water_ice_architecture_and_lighting_math(self) -> None:
        water = (ROOT / "references/water-and-ice.md").read_text(encoding="utf-8")
        architecture = (ROOT / "references/pack-architecture.md").read_text(encoding="utf-8")
        lighting = (ROOT / "references/lighting-and-math.md").read_text(encoding="utf-8")
        self.assertIn("Beer–Lambert", water)
        self.assertIn("dpdy", water)
        self.assertIn("var<private>", architecture)
        self.assertIn("reads one `pack.wgsl` plus `pack.json`", architecture)
        self.assertIn("PCG3D", lighting)
        self.assertIn("3600 seconds", lighting)

    def test_block_cloud_dda_and_c6_mapping_pitfall_are_documented(self) -> None:
        guide = (ROOT / "references/sky-clouds-sun.md").read_text(encoding="utf-8")
        self.assertIn("Block-built clouds", guide)
        self.assertIn("current, updated", guide)
        self.assertIn("boundary times after every step", guide)
        self.assertIn("C2/C5/C6", guide)
        self.assertIn("scale*32", guide)

    def test_skill_explains_hide_and_repaint_without_claiming_geometry_editing(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        guide = (ROOT / "references/sky-clouds-sun.md").read_text(encoding="utf-8")
        self.assertIn("painted replacement is possible", skill.lower())
        self.assertIn("hide-and-repaint approximation", guide)
        self.assertIn("shared per-pixel mask", guide)
        self.assertIn("above/without that fog", guide)

    def test_known_upstream_moon_cover_bug_is_documented(self) -> None:
        guide = (ROOT / "references/sky-clouds-sun.md").read_text(encoding="utf-8")
        self.assertIn("divided by `packMoonHalfWidth`", guide)
        self.assertIn("pack_hideMoonCover(uRaw, vRaw)", guide)
        self.assertIn("S5 moon-cover double-normalization", (ROOT / "SKILL.md").read_text(encoding="utf-8"))

    def test_cloud_bake_and_continuous_mapping_are_explicit(self) -> None:
        guide = (ROOT / "references/sky-clouds-sun.md").read_text(encoding="utf-8")
        self.assertIn("packCloudScale * 32.0", guide)
        self.assertIn("twice the frequency", guide)
        self.assertIn("world-to-texel mapping helper", guide)
        api = (ROOT / "references/api-v5.md").read_text(encoding="utf-8")
        self.assertIn("bloxdCloudTextureSize", api)
        self.assertIn("capped at ±16", api)


if __name__ == "__main__":
    unittest.main()
