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
        self.assertIn("reads **every `.wgsl` file**", architecture)
        self.assertNotIn("reads one `pack.wgsl` plus `pack.json`", architecture)
        self.assertIn("PCG3D", lighting)
        self.assertIn("3600 seconds", lighting)


    def test_loader_contract_does_not_require_a_special_wgsl_entry_file(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        api = (ROOT / "references/api-v5.md").read_text(encoding="utf-8")
        architecture = (ROOT / "references/pack-architecture.md").read_text(encoding="utf-8")
        packaging = (ROOT / "references/validation-and-packaging.md").read_text(encoding="utf-8")
        for document in (skill, api, architecture, packaging):
            self.assertIn("lexicographic path order", document)
        self.assertIn("not a special entry point", architecture)
        self.assertIn("no specific WGSL filename is required", api)
        self.assertNotIn("single packaged `pack.wgsl`", packaging)

    def test_pack_preprocessor_flags_are_global_and_have_strict_syntax(self) -> None:
        api = (ROOT / "references/api-v5.md").read_text(encoding="utf-8")
        architecture = (ROOT / "references/pack-architecture.md").read_text(encoding="utf-8")
        for document in (api, architecture):
            self.assertIn("collects `#define` flags from every WGSL file", document)
            self.assertIn("`#elif`", document)
            self.assertIn("case-insensitive", document)
            self.assertIn("undefined", document.lower())
        self.assertIn("before it evaluates any `#ifdef`", architecture)

    def test_water_opacity_stack_documents_glint_addition_foam_max_and_strict_floor(self) -> None:
        water = (ROOT / "references/water-and-ice.md").read_text(encoding="utf-8")
        for term in ("TEXEL_GLINT_ALPHA", "glint.x * TEXEL_GLINT * TEXEL_GLINT_ALPHA", "max(alpha, foam * FOAM_OPACITY)", "Strict floor and clamp"):
            self.assertIn(term, water)
        stack = water[water.index("## 7. Compose water opacity"): ]
        self.assertLess(stack.index("Texel glint"), stack.index("Shore foam"))
        self.assertLess(stack.index("Shore foam"), stack.index("Strict floor and clamp"))

    def test_wgsl_math_guide_covers_select_rounding_and_salted_hash_streams(self) -> None:
        lighting = (ROOT / "references/lighting-and-math.md").read_text(encoding="utf-8")
        self.assertIn("select(falseValue, trueValue, condition)", lighting)
        self.assertIn("condition is a `bool`", lighting)
        self.assertIn("both candidate expressions may be evaluated", lighting)
        self.assertIn("truncates toward zero", lighting)
        self.assertIn("distinct fixed integer salt", lighting)
        self.assertIn("dayBySun(sun)", lighting)
        self.assertIn("`daylight(light)`", lighting)

    def test_minimal_manifest_requires_only_api_version_and_name(self) -> None:
        packaging = (ROOT / "references/validation-and-packaging.md").read_text(encoding="utf-8")
        manual = (ROOT / "references/upstream/ja/00-full.md").read_text(encoding="utf-8")
        self.assertIn("only required `pack.json` fields are `apiVersion`", packaging)
        self.assertIn("検証が要求するのは `apiVersion` と `name` だけ", manual)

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
