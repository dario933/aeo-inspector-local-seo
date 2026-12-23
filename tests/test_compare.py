import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "city-page-seo"
sys.path.insert(0, str(SKILL / "scripts"))
import compare

SAMPLE = SKILL / "references" / "demo.json"
ROWS = json.loads(SAMPLE.read_text(encoding="utf-8"))


class TestCityPages(unittest.TestCase):
    def setUp(self):
        self.pair = copy.deepcopy(ROWS[:2])

    def outcome(self):
        return compare.review(self.pair)["pairs"][0]

    def run_tool(self, path):
        return subprocess.run(
            [sys.executable, "-B", str(SKILL / "scripts/compare.py"), str(path)],
            capture_output=True, text=True, timeout=5, check=False,
        )

    def test_all_pairs(self):
        report = compare.review(ROWS)
        self.assertEqual(len(report["pairs"]), 3)
        self.assertEqual([p["places_masked"] for p in report["pages"]], [1, 1, 1])

    def test_city_swap_masks_longest_variant(self):
        self.assertEqual(self.outcome()["overlap_pct"], 100)

    def test_material_exception_survives(self):
        report = compare.review(ROWS)
        self.assertEqual(report["pairs"][1]["finding"], "high overlap")
        self.assertLess(report["pairs"][1]["overlap_pct"], 100)

    def test_partial_place_not_replaced(self):
        self.pair[0]["places"] = ["Lin"]
        self.assertEqual(self.outcome()["finding"], "check place names")
        self.assertIsNone(self.outcome()["overlap_pct"])

    def test_only_change_in_fee(self):
        self.pair[0]["text"] += " The item costs $49."
        self.pair[1]["text"] += " The item costs $490."
        self.assertLess(self.outcome()["overlap_pct"], 100)

    def test_punctuation_case_unicode(self):
        self.pair[0]["text"] = self.pair[0]["text"].replace("Lincoln, Nebraska", "SAN  JOSÉ")
        self.pair[0]["places"] = ["San Jose\u0301"]
        self.assertEqual(self.outcome()["overlap_pct"], 100)

    def test_shared_template_with_long_addition(self):
        self.pair[1]["text"] += " " + " ".join(f"addition{i}" for i in range(45))
        self.assertEqual(self.outcome()["finding"], "shorter phrase set largely repeated")

    def test_distinct_pages(self):
        self.pair[1]["text"] = "Omaha " + " ".join(f"fact{i}" for i in range(60))
        self.assertEqual(self.outcome()["finding"], "inspect differences")

    def test_short(self):
        self.pair[0]["text"] = "Lincoln service."
        self.assertIsNone(self.outcome()["overlap_pct"])

    def test_repetition(self):
        self.pair[0]["text"] = "Lincoln pickup " * 40
        self.assertIsNone(self.outcome()["overlap_pct"])

    def test_duplicate_labels(self):
        self.pair[0]["label"] = " Omaha, NE "
        with self.assertRaises(ValueError):
            self.outcome()

    def test_invalid_pages(self):
        for changes in ({"places": []}, {"places": [""]}, {"places": [1]},
                        {"label": False}, {"text": " "}, {"text": "<p>copy</p>"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compare.review([{**ROWS[0], **changes}, ROWS[1]])

    def test_input_limits(self):
        for rows in ([], None, ROWS[:1], ROWS * 9):
            with self.subTest(rows_type=type(rows)), self.assertRaises(ValueError):
                compare.review(rows)

    def test_example_cli(self):
        result = self.run_tool(SAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), compare.review(ROWS))
        self.assertNotIn("driveway", result.stdout)

    def test_bad_cli_data(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            for data in (b"{", b"x" * 1_000_001, b"\xff"):
                path.write_bytes(data)
                self.assertEqual(self.run_tool(path).returncode, 2)

    def test_skill_contract(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: " + SKILL.name + "\n"))
        self.assertIn("description: ", text.split("---")[1])
        self.assertTrue((SKILL / "references" / "example.md").is_file())


if __name__ == "__main__":
    unittest.main()
